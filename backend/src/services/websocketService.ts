import { Server as HttpServer } from 'http';
import http from 'http';
import { WebSocketServer, WebSocket } from 'ws';
import jwt from 'jsonwebtoken';
import { config } from '../config';
import { logger } from '../utils/logger';
import { executionService } from '../services/executionService';

interface AuthenticatedSocket extends WebSocket {
  userId?: string;
  sessionId?: string;
  isAlive?: boolean;
}

export class WebSocketService {
  private wss: WebSocketServer;
  private clients = new Map<string, Set<AuthenticatedSocket>>();
  private heartbeatInterval: NodeJS.Timeout | null = null;

  constructor(server: HttpServer) {
    this.wss = new WebSocketServer({ server, path: '/ws' });
    this.init();
    logger.info('WebSocket server initialized');
  }

  private init() {
    this.wss.on('connection', (ws: AuthenticatedSocket, req) => {
      this.handleConnection(ws, req);
    });

    // Heartbeat to detect stale connections
    this.heartbeatInterval = setInterval(() => {
      this.wss.clients.forEach((ws: WebSocket) => {
        const socket = ws as AuthenticatedSocket;
        if (socket.isAlive === false) {
          this.removeClient(socket);
          return socket.terminate();
        }
        socket.isAlive = false;
        socket.ping();
      });
    }, 30000);

    this.wss.on('close', () => {
      if (this.heartbeatInterval) {
        clearInterval(this.heartbeatInterval);
      }
    });
  }

  private async handleConnection(ws: AuthenticatedSocket, req: any) {
    const url = new URL(req.url, `http://${req.headers.host}`);
    const token = url.searchParams.get('token');

    if (!token) {
      ws.close(4001, 'Authentication required');
      return;
    }

    try {
      const decoded = jwt.verify(token, config.jwt.secret) as { userId: string };
      ws.userId = decoded.userId;
      ws.isAlive = true;

      ws.on('pong', () => {
        ws.isAlive = true;
      });

      ws.on('message', (data) => {
        this.handleMessage(ws, data.toString());
      });

      ws.on('close', () => {
        this.removeClient(ws);
      });

      ws.on('error', (error) => {
        logger.error('WebSocket error:', error);
        this.removeClient(ws);
      });

      ws.send(JSON.stringify({
        event: 'connected',
        data: { userId: ws.userId },
        timestamp: new Date().toISOString(),
      }));

      logger.debug(`WebSocket connected: user ${ws.userId}`);
    } catch (error) {
      ws.close(4001, 'Invalid token');
    }
  }

  private async handleMessage(ws: AuthenticatedSocket, rawMessage: string) {
    try {
      const message = JSON.parse(rawMessage);

      switch (message.event) {
        case 'subscribe_session':
          this.subscribeToSession(ws, message.data.sessionId);
          break;

        case 'unsubscribe_session':
          this.unsubscribeFromSession(ws, message.data.sessionId);
          break;

        case 'start_execution':
          if (ws.userId && message.data.sessionId) {
            await executionService.startExecution(message.data.sessionId, ws.userId);
          }
          break;

        case 'pause_execution':
          if (ws.userId && message.data.sessionId) {
            await executionService.pauseExecution(message.data.sessionId, ws.userId);
          }
          break;

        case 'cancel_execution':
          if (ws.userId && message.data.sessionId) {
            await executionService.cancelExecution(message.data.sessionId, ws.userId);
          }
          break;

        case 'user_input':
          // Forward user input to runtime
          if (message.data.sessionId) {
            try {
              const inputUrl = new URL(`/input/${message.data.sessionId}`, config.agentRuntime.url);
              const inputBody = JSON.stringify({ input: message.data.input });
              // Force 127.0.0.1 for localhost to avoid IPv6 DNS resolution issue
              const inputHost = (inputUrl.hostname === 'localhost' || inputUrl.hostname === '::1')
                ? '127.0.0.1' : inputUrl.hostname;
              const inputReq = http.request({
                hostname: inputHost,
                port: parseInt(inputUrl.port || '80', 10),
                path: inputUrl.pathname,
                method: 'POST',
                headers: {
                  'Content-Type': 'application/json',
                  'X-Runtime-Secret': config.agentRuntime.secret,
                  'Content-Length': String(Buffer.byteLength(inputBody)),
                },
                timeout: 5000,
              });
              inputReq.on('error', () => {});
              inputReq.write(inputBody);
              inputReq.end();
            } catch {}
          }
          break;

        default:
          ws.send(JSON.stringify({
            event: 'error',
            data: { message: `Unknown event: ${message.event}` },
            timestamp: new Date().toISOString(),
          }));
      }
    } catch (error: any) {
      ws.send(JSON.stringify({
        event: 'error',
        data: { message: error.message },
        timestamp: new Date().toISOString(),
      }));
    }
  }

  private subscribeToSession(ws: AuthenticatedSocket, sessionId: string) {
    ws.sessionId = sessionId;
    if (!this.clients.has(sessionId)) {
      this.clients.set(sessionId, new Set());
    }
    this.clients.get(sessionId)!.add(ws);

    ws.send(JSON.stringify({
      event: 'subscribed',
      data: { sessionId },
      timestamp: new Date().toISOString(),
    }));

    logger.debug(`Client subscribed to session: ${sessionId}`);
  }

  private unsubscribeFromSession(ws: AuthenticatedSocket, sessionId: string) {
    const sessionClients = this.clients.get(sessionId);
    if (sessionClients) {
      sessionClients.delete(ws);
      if (sessionClients.size === 0) {
        this.clients.delete(sessionId);
      }
    }
    ws.sessionId = undefined;
  }

  private removeClient(ws: AuthenticatedSocket) {
    if (ws.sessionId) {
      this.unsubscribeFromSession(ws, ws.sessionId);
    }
  }

  // Send event to all clients subscribed to a session
  broadcastToSession(sessionId: string, event: string, data: any) {
    const sessionClients = this.clients.get(sessionId);
    if (!sessionClients) return;

    const message = JSON.stringify({
      event,
      data,
      timestamp: new Date().toISOString(),
    });

    sessionClients.forEach((client) => {
      if (client.readyState === WebSocket.OPEN) {
        client.send(message);
      }
    });
  }

  // Send event to a specific user
  sendToUser(userId: string, event: string, data: any) {
    const message = JSON.stringify({
      event,
      data,
      timestamp: new Date().toISOString(),
    });

    this.wss.clients.forEach((client: WebSocket) => {
      const socket = client as AuthenticatedSocket;
      if (socket.userId === userId && socket.readyState === WebSocket.OPEN) {
        socket.send(message);
      }
    });
  }

  getConnectedCount(): number {
    return this.wss.clients.size;
  }
}

export let wsService: WebSocketService;

export function initWebSocket(server: HttpServer): WebSocketService {
  wsService = new WebSocketService(server);
  return wsService;
}
