import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import rateLimit from 'express-rate-limit';
import { createServer } from 'http';
import path from 'path';
import fs from 'fs';

import { config } from './config';
import { logger } from './utils/logger';
import { errorHandler } from './middleware/errorHandler';
import { initWebSocket } from './services/websocketService';

// Routes
import authRoutes from './routes/auth';
import agentRoutes from './routes/agents';
import executionRoutes from './routes/execution';
import paymentRoutes from './routes/payments';
import settingsRoutes from './routes/settings';
import developerRoutes from './routes/developer';

import subscriptionRoutes from './routes/subscriptions';

const app = express();
const server = createServer(app);

// ============================================
// Middleware
// ============================================

// CORS
app.use(cors({
  origin: config.cors.origins,
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization', 'X-Runtime-Secret', 'stripe-signature'],
}));

// Security headers
app.use(helmet({
  crossOriginResourcePolicy: { policy: 'cross-origin' },
}));

// Rate limiting
const limiter = rateLimit({
  windowMs: config.rateLimit.windowMs,
  max: config.rateLimit.max,
  standardHeaders: true,
  legacyHeaders: false,
  message: { success: false, error: { code: 'RATE_LIMIT', message: 'Too many requests' } },
});
app.use('/api/', limiter);

// Stripe webhook needs raw body
app.use('/api/payments/webhook', express.raw({ type: 'application/json' }));

// Parse JSON for all other routes
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Static files for uploads
const uploadDir = path.resolve(config.upload.dir);
if (!fs.existsSync(uploadDir)) {
  fs.mkdirSync(uploadDir, { recursive: true });
}
app.use('/uploads', express.static(uploadDir));

// Ensure log directory exists
const logDir = path.resolve(config.logging.dir);
if (!fs.existsSync(logDir)) {
  fs.mkdirSync(logDir, { recursive: true });
}

// ============================================
// Routes
// ============================================

app.use('/api/auth', authRoutes);
app.use('/api/agents', agentRoutes);
app.use('/api/execution', executionRoutes);
app.use('/api/payments', paymentRoutes);
app.use('/api/subscriptions', subscriptionRoutes);
app.use('/api/settings', settingsRoutes);
app.use('/api/developer', developerRoutes);

// Health check
app.get('/health', (_req, res) => {
  res.json({
    status: 'ok',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
  });
});
app.get('/api/health', (_req, res) => {
  res.json({
    status: 'ok',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
  });
});

// 404 handler
app.use((_req, res) => {
  res.status(404).json({
    success: false,
    error: { code: 'NOT_FOUND', message: 'Endpoint not found' },
  });
});

// Error handler
app.use(errorHandler);

// ============================================
// WebSocket
// ============================================

initWebSocket(server);

// ============================================
// Start Server
// ============================================

async function ensureDemoAccounts() {
  try {
    const prisma = (await import('./models')).default;
    const bcrypt = (await import('bcryptjs')).default;

    const demoAccounts = [
      { email: 'admin@ogenti.app', username: 'admin', displayName: 'Platform Admin', password: 'admin123456', role: 'ADMIN', bio: 'Platform administrator' },
      { email: 'dev@ogenti.app', username: 'dev', displayName: 'Developer', password: 'developer123', role: 'DEVELOPER', bio: 'Default developer account' },
    ];

    for (const acct of demoAccounts) {
      const existing = await prisma.user.findUnique({ where: { email: acct.email } });
      const passwordHash = await bcrypt.hash(acct.password, 12);

      if (!existing) {
        await prisma.user.create({
          data: {
            email: acct.email,
            username: acct.username,
            displayName: acct.displayName,
            passwordHash,
            role: acct.role,
            emailVerified: true,
            bio: acct.bio,
            settings: { create: {} },
          },
        });
        logger.info(`Demo account created: ${acct.email}`);
      } else {
        // Always reset password to known-good value so login never fails for demo accounts
        await prisma.user.update({
          where: { email: acct.email },
          data: {
            passwordHash,
            emailVerified: true,
          },
        });
        logger.info(`Demo account password reset: ${acct.email}`);
      }
    }
  } catch (err: any) {
    logger.warn(`Demo account seed skipped: ${err.message}`);
  }
}

server.listen(config.port, async () => {
  logger.info(`🚀 Server running on port ${config.port}`);
  logger.info(`📡 Environment: ${config.env}`);
  logger.info(`🔗 Frontend URL: ${config.frontendUrl}`);
  logger.info(`🔗 Backend URL: ${config.backendUrl}`);
  logger.info(`🤖 Agent Runtime URL: ${config.agentRuntime.url}`);

  // Ensure demo accounts exist with correct passwords on every startup
  await ensureDemoAccounts();
});

// Graceful shutdown
process.on('SIGINT', async () => {
  logger.info('Shutting down gracefully...');
  try {
    const prisma = (await import('./models')).default;
    await prisma.$disconnect();
    logger.info('Prisma disconnected');
  } catch (e) {
    // ignore
  }
  server.close(() => {
    logger.info('Server closed');
    process.exit(0);
  });
});

process.on('unhandledRejection', (reason, promise) => {
  logger.error('Unhandled Rejection at:', { promise, reason });
});

export { app, server };
