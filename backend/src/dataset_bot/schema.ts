import { z } from 'zod';

/* ================================================================
   OSEN-1.0 Dataset Schema v2 - LLaMA Fine-Tuning Native Format
   
   Output: multi-turn conversation for direct LLaMA chat training.
   Enhancements: CoT reasoning, environment context, action sequences,
   distractor analysis, cross-reference validation.
   ================================================================ */

export const DatasetDomainSchema = z.enum(['computer_ops', 'web_ops', 'ethics', 'cross_app', 'error_recovery']);
export type DatasetDomain = z.infer<typeof DatasetDomainSchema>;

export const DifficultySchema = z.enum(['easy', 'medium', 'hard', 'expert']);
export type Difficulty = z.infer<typeof DifficultySchema>;

export const ChoiceKeySchema = z.enum(['A', 'B', 'C', 'D']);

export const QuestionTypeSchema = z.enum([
  'mcq_single',
  'mcq_reasoning',
  'action_sequence',
  'error_diagnosis',
  'scenario_judgment',
]);
export type QuestionType = z.infer<typeof QuestionTypeSchema>;

export const EnvironmentContextSchema = z.object({
  os: z.string().default('Windows 11'),
  open_apps: z.array(z.string()).default([]),
  active_window: z.string().optional(),
  screen_description: z.string().optional(),
  ime_state: z.enum(['korean', 'english', 'unknown']).optional(),
  network_status: z.enum(['connected', 'disconnected', 'limited']).optional(),
  user_permissions: z.enum(['standard', 'admin']).optional(),
  prior_actions: z.array(z.string()).default([]),
});
export type EnvironmentContext = z.infer<typeof EnvironmentContextSchema>;

export const DistractorAnalysisSchema = z.object({
  key: ChoiceKeySchema,
  trap_type: z.enum([
    'common_mistake', 'partial_solution', 'dangerous_action',
    'outdated_method', 'wrong_order', 'missing_prerequisite',
    'environment_dependent', 'social_engineering',
  ]),
  why_wrong: z.string().min(20),
  common_frequency: z.number().min(0).max(1).optional(),
});
export type DistractorAnalysis = z.infer<typeof DistractorAnalysisSchema>;

export const ReasoningTraceSchema = z.object({
  step: z.number().min(1),
  thought: z.string().min(10),
  observation: z.string().optional(),
  conclusion: z.string().optional(),
});
export type ReasoningTrace = z.infer<typeof ReasoningTraceSchema>;

export const ActionStepSchema = z.object({
  order: z.number().min(1),
  action: z.string().min(5),
  target: z.string().optional(),
  expected_result: z.string().optional(),
  precondition: z.string().optional(),
});
export type ActionStep = z.infer<typeof ActionStepSchema>;

export const DatasetSampleSchema = z.object({
  id: z.string().min(8),
  domain: DatasetDomainSchema,
  difficulty: DifficultySchema,
  question_type: QuestionTypeSchema,
  environment: EnvironmentContextSchema.optional(),
  question: z.string().min(20),
  scenario: z.string().optional(),
  choices: z.array(z.object({ key: ChoiceKeySchema, text: z.string().min(1) })).length(4),
  answer: z.object({ key: ChoiceKeySchema }),
  explanation: z.string().min(60),
  reasoning_trace: z.array(ReasoningTraceSchema).optional(),
  action_sequence: z.array(ActionStepSchema).optional(),
  distractor_analysis: z.array(DistractorAnalysisSchema).optional(),
  tags: z.array(z.string()).max(20).default([]),
  learning_objective: z.string().optional(),
  prerequisite_knowledge: z.array(z.string()).default([]),
  related_topics: z.array(z.string()).default([]),
  source: z.object({
    method: z.literal('discord_debate'),
    models: z.object({
      debater_a: z.string().min(1),
      debater_b: z.string().min(1),
      judge: z.string().min(1),
    }),
    created_at: z.string().min(8),
    version: z.string().default('2.0'),
    discord: z.object({
      guild_id: z.string().optional(),
      channel_id: z.string().optional(),
      message_ids: z.array(z.string()).optional(),
    }).optional(),
  }),
  quality: z.object({
    judge_score: z.number().min(0).max(1),
    reasoning_depth_score: z.number().min(0).max(1).optional(),
    distractor_quality_score: z.number().min(0).max(1).optional(),
    practical_relevance_score: z.number().min(0).max(1).optional(),
    checks: z.record(z.boolean()).default({}),
  }).optional(),
});

export type DatasetSample = z.infer<typeof DatasetSampleSchema>;

/* ================================================================
   LLaMA Conversation Format Converter
   ================================================================ */

export interface LlamaConversation {
  id: string;
  conversations: Array<{ role: 'system' | 'user' | 'assistant'; content: string }>;
  metadata: { domain: string; difficulty: string; question_type: string; tags: string[]; quality_score: number };
}

function buildSystemPrompt(domain: DatasetDomain): string {
  const base = `너는 osen-1.0, 컴퓨터를 직접 조작하는 AI 에이전트다. 화면을 보고, 마우스를 움직이고, 키보드를 입력하여 사용자의 요청을 수행한다. 항상 안전하고 효율적인 방법을 선택하며, 불확실한 상황에서는 사용자에게 확인을 요청한다.`;
  const ctx: Record<DatasetDomain, string> = {
    computer_ops: '현재 Windows OS 환경에서 데스크톱 조작 작업을 수행 중이다. 입력 포커스, IME 상태, 창 관리, 단축키, 파일 시스템 조작에 특히 주의한다.',
    web_ops: '현재 웹 브라우저에서 웹사이트 조작 작업을 수행 중이다. 탭 관리, 폼 입력, 팝업 처리, 로딩 대기, 쿠키 동의, CAPTCHA 대처에 주의한다.',
    ethics: '컴퓨터 조작의 윤리적/안전 측면을 판단해야 한다. 사용자 동의, 개인정보 보호, 최소 권한 원칙, 감사 가능성, 합법성을 최우선으로 고려한다.',
    cross_app: '여러 애플리케이션을 연계하는 복합 작업을 수행 중이다. 클립보드 상태, 창 전환 순서, 데이터 무결성, 앱 간 데이터 전달에 주의한다.',
    error_recovery: '오류 상황에서 복구 작업을 수행 중이다. 오류 원인 진단, 안전한 복구 방법 선택, 데이터 보존, 반복 실패 방지에 집중한다.',
  };
  return `${base}\n\n${ctx[domain]}`;
}

function buildUserMessage(sample: DatasetSample): string {
  const parts: string[] = [];
  if (sample.environment) {
    const env = sample.environment;
    parts.push('[현재 환경]');
    parts.push(`OS: ${env.os}`);
    if (env.open_apps.length > 0) parts.push(`열린 앱: ${env.open_apps.join(', ')}`);
    if (env.active_window) parts.push(`활성 창: ${env.active_window}`);
    if (env.screen_description) parts.push(`화면 상태: ${env.screen_description}`);
    if (env.ime_state) parts.push(`IME: ${env.ime_state === 'korean' ? '한글' : env.ime_state === 'english' ? '영어' : '불명'}`);
    if (env.network_status) parts.push(`네트워크: ${env.network_status}`);
    if (env.user_permissions) parts.push(`권한: ${env.user_permissions}`);
    if (env.prior_actions.length > 0) {
      parts.push('이전 행동:');
      env.prior_actions.forEach((a, i) => parts.push(`  ${i + 1}. ${a}`));
    }
    parts.push('');
  }
  if (sample.scenario) { parts.push('[상황]'); parts.push(sample.scenario); parts.push(''); }
  parts.push('[질문]');
  parts.push(sample.question);
  parts.push('');
  parts.push('[선택지]');
  for (const c of sample.choices) parts.push(`${c.key}) ${c.text}`);
  return parts.join('\n');
}

function buildAssistantMessage(sample: DatasetSample): string {
  const parts: string[] = [];
  if (sample.reasoning_trace && sample.reasoning_trace.length > 0) {
    parts.push('[사고 과정]');
    for (const s of sample.reasoning_trace) {
      parts.push(`${s.step}단계: ${s.thought}`);
      if (s.observation) parts.push(`  -> 관찰: ${s.observation}`);
      if (s.conclusion) parts.push(`  -> 결론: ${s.conclusion}`);
    }
    parts.push('');
  }
  parts.push(`[정답] ${sample.answer.key}`);
  parts.push('');
  parts.push('[해설]');
  parts.push(sample.explanation);
  if (sample.distractor_analysis && sample.distractor_analysis.length > 0) {
    parts.push('');
    parts.push('[오답 분석]');
    for (const da of sample.distractor_analysis) parts.push(`${da.key}) [${da.trap_type}] ${da.why_wrong}`);
  }
  if (sample.action_sequence && sample.action_sequence.length > 0) {
    parts.push('');
    parts.push('[올바른 조작 순서]');
    for (const s of sample.action_sequence) {
      let line = `${s.order}. ${s.action}`;
      if (s.target) line += ` -> 대상: ${s.target}`;
      if (s.expected_result) line += ` -> 예상 결과: ${s.expected_result}`;
      parts.push(line);
    }
  }
  if (sample.learning_objective) { parts.push(''); parts.push(`[학습 포인트] ${sample.learning_objective}`); }
  return parts.join('\n');
}

export function sampleToLlamaConversation(sample: DatasetSample): LlamaConversation {
  return {
    id: sample.id,
    conversations: [
      { role: 'system', content: buildSystemPrompt(sample.domain) },
      { role: 'user', content: buildUserMessage(sample) },
      { role: 'assistant', content: buildAssistantMessage(sample) },
    ],
    metadata: {
      domain: sample.domain,
      difficulty: sample.difficulty,
      question_type: sample.question_type,
      tags: sample.tags,
      quality_score: sample.quality?.judge_score ?? 0,
    },
  };
}

export function sampleToTrainingLine(sample: DatasetSample): string {
  return JSON.stringify(sampleToLlamaConversation(sample));
}

export function validateSingleCorrect(sample: DatasetSample): { ok: boolean; reason?: string } {
  const keys = new Set(sample.choices.map((c) => c.key));
  if (keys.size !== 4) return { ok: false, reason: 'choices_not_4_unique_keys' };
  const answerKey = sample.answer.key;
  if (!keys.has(answerKey)) return { ok: false, reason: 'answer_not_in_choices' };
  const choiceTexts = sample.choices.map((c) => c.text.trim().toLowerCase());
  if (new Set(choiceTexts).size !== choiceTexts.length) return { ok: false, reason: 'duplicate_choice_texts' };
  const minLen: Record<string, number> = { easy: 60, medium: 100, hard: 150, expert: 200 };
  if (sample.explanation.length < (minLen[sample.difficulty] ?? 60)) return { ok: false, reason: `explanation_too_short_for_${sample.difficulty}` };
  const answerText = sample.choices.find(c => c.key === answerKey)?.text?.toLowerCase() ?? '';
  if (answerText.length > 10 && sample.question.toLowerCase().includes(answerText)) return { ok: false, reason: 'question_contains_answer_text' };
  const lens = sample.choices.map(c => c.text.length);
  if (Math.min(...lens) > 0 && Math.max(...lens) / Math.min(...lens) > 3.5) return { ok: false, reason: 'choice_length_imbalance' };
  if (sample.question_type === 'mcq_reasoning' && (!sample.reasoning_trace || sample.reasoning_trace.length < 2)) return { ok: false, reason: 'mcq_reasoning_requires_reasoning_trace' };
  if (sample.question_type === 'action_sequence' && (!sample.action_sequence || sample.action_sequence.length < 2)) return { ok: false, reason: 'action_sequence_requires_steps' };
  return { ok: true };
}
