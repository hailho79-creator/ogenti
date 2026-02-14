import { Router, Request, Response, NextFunction } from 'express';
import { authenticate, optionalAuth, requireDeveloper, AuthRequest } from '../middleware/auth';
import { validate } from '../middleware/validation';
import { agentCreateSchema, agentUpdateSchema, agentQuerySchema, reviewSchema } from '../utils/validators';
import { agentService } from '../services/agentService';
import { agentReviewService } from '../services/agentReviewService';

const router = Router();

// GET /api/agents - List agents (public)
router.get('/', optionalAuth, validate(agentQuerySchema, 'query'), async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const result = await agentService.list(req.query as any);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// GET /api/agents/purchased - Get user's purchased agents
router.get('/purchased', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const purchases = await agentService.getPurchasedAgents(req.userId!);
    res.json({ success: true, data: purchases });
  } catch (error) {
    next(error);
  }
});

// GET /api/agents/my - Get developer's own agents
router.get('/my', authenticate, requireDeveloper, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const agents = await agentService.getDeveloperAgents(req.userId!);
    res.json({ success: true, data: agents });
  } catch (error) {
    next(error);
  }
});

// GET /api/agents/:id - Get agent by ID
router.get('/:id', optionalAuth, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const agent = await agentService.getById(req.params.id);
    res.json({ success: true, data: agent });
  } catch (error) {
    next(error);
  }
});

// GET /api/agents/slug/:slug - Get agent by slug
router.get('/slug/:slug', optionalAuth, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const agent = await agentService.getBySlug(req.params.slug);
    res.json({ success: true, data: agent });
  } catch (error) {
    next(error);
  }
});

// POST /api/agents - Create agent (developer only)
router.post('/', authenticate, requireDeveloper, validate(agentCreateSchema), async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const agent = await agentService.create(req.userId!, req.body);
    res.status(201).json({ success: true, data: agent });
  } catch (error) {
    next(error);
  }
});

// PUT /api/agents/:id - Update agent
router.put('/:id', authenticate, requireDeveloper, validate(agentUpdateSchema), async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const agent = await agentService.update(req.params.id, req.userId!, req.body);
    res.json({ success: true, data: agent });
  } catch (error) {
    next(error);
  }
});

// POST /api/agents/:id/publish
router.post('/:id/publish', authenticate, requireDeveloper, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const agent = await agentService.publish(req.params.id, req.userId!);
    res.json({ success: true, data: agent });
  } catch (error) {
    next(error);
  }
});

// POST /api/agents/:id/unpublish
router.post('/:id/unpublish', authenticate, requireDeveloper, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    await agentService.unpublish(req.params.id, req.userId!);
    res.json({ success: true });
  } catch (error) {
    next(error);
  }
});

// DELETE /api/agents/:id
router.delete('/:id', authenticate, requireDeveloper, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    await agentService.delete(req.params.id, req.userId!);
    res.json({ success: true });
  } catch (error) {
    next(error);
  }
});

// POST /api/agents/:id/reviews
router.post('/:id/reviews', authenticate, validate(reviewSchema), async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const review = await agentService.addReview(req.params.id, req.userId!, req.body);
    res.status(201).json({ success: true, data: review });
  } catch (error) {
    next(error);
  }
});

// GET /api/agents/:id/reviews
router.get('/:id/reviews', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const page = parseInt(req.query.page as string) || 1;
    const limit = parseInt(req.query.limit as string) || 20;
    const result = await agentService.getReviews(req.params.id, page, limit);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// GET /api/agents/:id/access - Check if user has access to agent
router.get('/:id/access', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const hasAccess = await agentService.hasAccess(req.userId!, req.params.id);
    res.json({ success: true, data: { hasAccess } });
  } catch (error) {
    next(error);
  }
});

// GET /api/agents/:id/review-report - Get security review report
router.get('/:id/review-report', authenticate, requireDeveloper, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const report = await agentReviewService.getReviewReport(req.params.id);
    res.json({ success: true, data: report });
  } catch (error) {
    next(error);
  }
});

// POST /api/agents/:id/re-review - Re-submit rejected agent for review
router.post('/:id/re-review', authenticate, requireDeveloper, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const report = await agentReviewService.reReview(req.params.id, req.userId!);
    const status = report.verdict === 'APPROVED' ? 'published' : 'rejected';
    res.json({
      success: true,
      data: {
        verdict: report.verdict,
        overallRisk: report.overallRisk,
        summary: report.summary,
        findingCount: report.findings.length,
        status,
      },
    });
  } catch (error) {
    next(error);
  }
});

export default router;
