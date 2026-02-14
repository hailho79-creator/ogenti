import { Request, Response, NextFunction } from 'express';
import jwt from 'jsonwebtoken';
import { config } from '../config';
import prisma from '../models';
import { logger } from '../utils/logger';
import { hashApiKey } from '../utils/crypto';

export interface AuthRequest extends Request {
  userId?: string;
  userRole?: string;
}

interface JwtPayload {
  userId: string;
  role: string;
}

export const authenticate = async (
  req: AuthRequest,
  res: Response,
  next: NextFunction
): Promise<void> => {
  try {
    const authHeader = req.headers.authorization;
    if (!authHeader) {
      res.status(401).json({ success: false, error: { code: 'UNAUTHORIZED', message: 'No authorization header' } });
      return;
    }

    // Support both Bearer token and API key
    if (authHeader.startsWith('Bearer ')) {
      const token = authHeader.substring(7);
      const decoded = jwt.verify(token, config.jwt.secret) as JwtPayload;
      req.userId = decoded.userId;
      req.userRole = decoded.role;
    } else if (authHeader.startsWith('ApiKey ')) {
      const apiKey = authHeader.substring(7);
      const keyHash = hashApiKey(apiKey);
      const dbKey = await prisma.developerApiKey.findUnique({ where: { keyHash } });

      if (!dbKey) {
        res.status(401).json({ success: false, error: { code: 'INVALID_API_KEY', message: 'Invalid API key' } });
        return;
      }

      if (dbKey.expiresAt && dbKey.expiresAt < new Date()) {
        res.status(401).json({ success: false, error: { code: 'EXPIRED_API_KEY', message: 'API key has expired' } });
        return;
      }

      await prisma.developerApiKey.update({
        where: { id: dbKey.id },
        data: { lastUsedAt: new Date() },
      });

      req.userId = dbKey.userId;
      req.userRole = 'DEVELOPER';
    } else {
      res.status(401).json({ success: false, error: { code: 'UNAUTHORIZED', message: 'Invalid authorization format' } });
      return;
    }

    next();
  } catch (error) {
    if (error instanceof jwt.TokenExpiredError) {
      res.status(401).json({ success: false, error: { code: 'TOKEN_EXPIRED', message: 'Token has expired' } });
      return;
    }
    if (error instanceof jwt.JsonWebTokenError) {
      res.status(401).json({ success: false, error: { code: 'INVALID_TOKEN', message: 'Invalid token' } });
      return;
    }
    logger.error('Auth middleware error:', error);
    res.status(500).json({ success: false, error: { code: 'INTERNAL_ERROR', message: 'Authentication error' } });
  }
};

export const optionalAuth = async (
  req: AuthRequest,
  _res: Response,
  next: NextFunction
): Promise<void> => {
  try {
    const authHeader = req.headers.authorization;
    if (authHeader?.startsWith('Bearer ')) {
      const token = authHeader.substring(7);
      const decoded = jwt.verify(token, config.jwt.secret) as JwtPayload;
      req.userId = decoded.userId;
      req.userRole = decoded.role;
    }
  } catch {
    // Ignore auth errors for optional auth
  }
  next();
};

export const requireRole = (...roles: string[]) => {
  return (req: AuthRequest, res: Response, next: NextFunction): void => {
    if (!req.userRole || !roles.includes(req.userRole)) {
      res.status(403).json({
        success: false,
        error: { code: 'FORBIDDEN', message: 'Insufficient permissions' },
      });
      return;
    }
    next();
  };
};

export const requireDeveloper = requireRole('DEVELOPER', 'ADMIN');
export const requireAdmin = requireRole('ADMIN');
