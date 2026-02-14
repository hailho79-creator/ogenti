import { Router, Response, NextFunction } from 'express';
import { authenticate, AuthRequest } from '../middleware/auth';
import { subscriptionService } from '../services/subscriptionService';

const router = Router();

// GET /api/subscriptions/tiers - Get available subscription tiers
router.get('/tiers', (_req, res) => {
  const tiers = subscriptionService.getTiers();
  res.json({ success: true, data: tiers });
});

// GET /api/subscriptions/me - Get current user subscription
router.get('/me', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const sub = await subscriptionService.getUserSubscription(req.userId!);
    res.json({ success: true, data: sub });
  } catch (error) {
    next(error);
  }
});

// GET /api/subscriptions/can-execute - Check if user can execute
router.get('/can-execute', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const result = await subscriptionService.canExecute(req.userId!);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// POST /api/subscriptions/create - Start a new subscription
router.post('/create', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const { tierId, billingCycle } = req.body;
    if (!tierId || !billingCycle) {
      res.status(400).json({ success: false, error: { message: 'tierId and billingCycle required' } });
      return;
    }
    const result = await subscriptionService.createSubscription(req.userId!, tierId, billingCycle);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// POST /api/subscriptions/confirm - Confirm subscription after payment
router.post('/confirm', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const { subscriptionId } = req.body;
    if (!subscriptionId) {
      res.status(400).json({ success: false, error: { message: 'subscriptionId required' } });
      return;
    }
    const result = await subscriptionService.confirmSubscription(req.userId!, subscriptionId);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// POST /api/subscriptions/cancel - Cancel current subscription
router.post('/cancel', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const result = await subscriptionService.cancelSubscription(req.userId!);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// POST /api/subscriptions/change - Change subscription tier
router.post('/change', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const { tierId, billingCycle } = req.body;
    const result = await subscriptionService.changeTier(req.userId!, tierId, billingCycle);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// ============================================
// Premium Trial (Endowment Effect / Loss Aversion)
// ============================================

// POST /api/subscriptions/trial/start - Start a 3-day Apex trial
router.post('/trial/start', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const result = await subscriptionService.startPremiumTrial(req.userId!);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// GET /api/subscriptions/trial/status - Get trial status with loss-aversion messaging
router.get('/trial/status', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const result = await subscriptionService.getTrialStatus(req.userId!);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

export default router;
