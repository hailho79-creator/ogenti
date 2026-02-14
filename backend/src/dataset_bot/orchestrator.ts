import crypto from 'crypto';
import type { DatasetDomain, Difficulty, DatasetSample, QuestionType } from './schema';
import { DatasetSampleSchema, validateSingleCorrect } from './schema';
import { DeepSeekClient } from './deepseek';
import type { ChatMessage } from './deepseek';
import { debaterSystemPrompt, judgeSystemPrompt, judgeUserPromptWithContext, mediatorSystemPrompt, selectQuestionType } from './prompts';
import type { JsonlStorage } from './storage';
import { salvageMalformedJudgeRaw } from './recovery_helpers';

export interface DebateModels {
  debaterA: string;
  debaterB: string;
  judge: string;
}

export interface GenerateParams {
  domain: DatasetDomain;
  difficulty: Difficulty;
  models: DebateModels;
  createdAtIso: string;
  discord?: {
    guild_id?: string;
    channel_id?: string;
    thread_id?: string;
    message_ids?: string[];
  };
}

export interface JudgeEnvelope {
  verdict: 'PASS' | 'REJECT';
  score: number;
  dimension_scores?: {
    single_answer?: number;
    realism?: number;
    reasoning_depth?: number;
    distractor_quality?: number;
    safety_ethics?: number;
    format_completeness?: number;
  };
  reasons: string[];
  sample?: {
    domain: DatasetDomain;
    difficulty: Difficulty;
    question_type?: string;
    environment?: any;
    question: string;
    scenario?: string;
    choices: { key: 'A' | 'B' | 'C' | 'D'; text: string }[];
    answer: { key: 'A' | 'B' | 'C' | 'D' };
    explanation: string;
    reasoning_trace?: any[];
    action_sequence?: any[];
    distractor_analysis?: any[];
    tags?: string[];
    learning_objective?: string;
    prerequisite_knowledge?: string[];
    related_topics?: string[];
  };
}

export class DatasetOrchestrator {
  constructor(
    private llm: DeepSeekClient,
    private storage: JsonlStorage,
  ) {}

  private extractFirstJsonObject(text: string): string | null {
    const start = text.indexOf('{');
    if (start === -1) return null;
    let depth = 0;
    for (let i = start; i < text.length; i++) {
      const ch = text[i];
      if (ch === '{') depth++;
      else if (ch === '}') {
        depth--;
        if (depth === 0) return text.slice(start, i + 1);
      }
    }
    return null; // incomplete
  }

  private async repairJudgeJson(params: GenerateParams, raw: string): Promise<JudgeEnvelope | null> {
    // 1) quick-extract any JSON-like substring and try parsing
    try {
      const extracted = this.extractFirstJsonObject(raw || '');
      if (extracted) {
        try {
          const parsed = JSON.parse(extracted);
          console.log('[Orchestrator] repairJudgeJson: extracted JSON parsed directly');
          return parsed as JudgeEnvelope;
        } catch (e) {
          // fall through to LLM repair
          console.log('[Orchestrator] repairJudgeJson: extracted JSON parse failed, will attempt LLM repair');
        }
      }
    } catch (e) {
      console.warn('[Orchestrator] repairJudgeJson: extraction error', e);
    }

    // 2) ask LLM to convert the raw into a single valid JSON object
    try {
      const repaired = await this.llm.chatOnce({
        model: params.models.judge,
        messages: [
          { role: 'system', content: judgeSystemPrompt(params.domain, params.difficulty) },
          {
            role: 'user',
            content:
              'You must output ONLY a single valid JSON object that matches the required schema. No markdown. No extra text.\n' +
              'The previous output was invalid JSON. Convert it into valid JSON while preserving the intent.\n\n' +
              raw,
          },
        ],
        temperature: 0.0,
        max_tokens: 1200,
      });

      // sometimes the LLM still returns extra text; extract first JSON object
      const extracted = this.extractFirstJsonObject(repaired.text || '');
      const candidate = extracted ? extracted : repaired.text;
      return JSON.parse(candidate.trim()) as JudgeEnvelope;
    } catch (e) {
      console.warn('[Orchestrator] repairJudgeJson failed to repair judge output:', (e as any)?.message || e);
      return null;
    }
  }

  private async streamWithContinuation(params: {
    model: string;
    messages: ChatMessage[];
    temperature: number;
    max_tokens: number;
    onDelta?: (delta: string) => void;
    maxContinuations?: number;
  }): Promise<{ text: string; finishReason?: string }> {
    const maxContinuations = Math.max(0, params.maxContinuations ?? 2);

    let allText = '';
    let currentMessages = [...params.messages];

    for (let attempt = 0; attempt <= maxContinuations; attempt++) {
      let res: { text: string; finishReason?: string };
      try {
        res = await this.llm.chatStream({
          model: params.model,
          messages: currentMessages,
          temperature: params.temperature,
          max_tokens: params.max_tokens,
          onDelta: (d) => {
            allText += d;
            params.onDelta?.(d);
          },
        });
      } catch (e: any) {
        console.warn(`[Orchestrator] streamWithContinuation fallback to chatOnce: ${(e as any)?.message || String(e)}`);
        const fallback = await this.llm.chatOnce({
          model: params.model,
          messages: currentMessages,
          temperature: params.temperature,
          max_tokens: params.max_tokens,
        });
        allText += fallback.text;
        params.onDelta?.(fallback.text);
        return { text: allText, finishReason: undefined };
      }

      const isLengthStop = res.finishReason === 'length';
      if (!isLengthStop || attempt === maxContinuations) {
        return { text: allText, finishReason: res.finishReason };
      }

      currentMessages = [
        ...currentMessages,
        { role: 'assistant', content: res.text },
        {
          role: 'user',
          content:
            'Continue exactly from where you stopped. Do not repeat any previous text. Output only the continuation.',
        },
      ];
    }

    return { text: allText };
  }

  async generateOne(
    params: GenerateParams,
    hooks: {
      onDebaterDelta?: (who: 'A' | 'B', delta: string) => void;
      onMediatorDelta?: (delta: string) => void;
      onJudgeDelta?: (delta: string) => void;
      onTurnFinished?: (who: 'A' | 'B' | 'Mediator' | 'Judge', text: string) => Promise<void>;
    } = {},
  ): Promise<{ accepted: boolean; sample?: DatasetSample; envelope: JudgeEnvelope; debateA: string; debateB: string }>{
    const maxTurns = Math.max(6, Math.min(30, Number(process.env.DATASET_MAX_TURNS || '12')));

    const transcriptA: string[] = [];
    const transcriptB: string[] = [];
    const mediatorNotes: string[] = [];

    let finalProposal = '';

    const buildContext = () => {
      const aLog = transcriptA.join('\n\n');
      const bLog = transcriptB.join('\n\n');
      const mLog = mediatorNotes.join('\n\n');
      return { aLog, bLog, mLog };
    };

    const tryExtractFinalProposal = (text: string): string => {
      if (!text.includes('CONSENSUS_CALL_JUDGE')) return '';
      const start = text.indexOf('FINAL_PROPOSAL');
      if (start === -1) {
        const markerPos = text.indexOf('CONSENSUS_CALL_JUDGE');
        const afterMarker = text.slice(markerPos + 'CONSENSUS_CALL_JUDGE'.length).trim();
        if (!afterMarker) return '';
        return ['FINAL_PROPOSAL', afterMarker, 'END_FINAL_PROPOSAL'].join('\n');
      }
      const end = text.indexOf('END_FINAL_PROPOSAL', start);
      if (end === -1) {
        return `${text.slice(start).trim()}\nEND_FINAL_PROPOSAL`;
      }
      return text.slice(start, end + 'END_FINAL_PROPOSAL'.length).trim();
    };

    let nextSpeaker: 'A' | 'B' = 'A';
    for (let turn = 1; turn <= maxTurns; turn++) {
      console.log(`[Orchestrator] Turn ${turn}/${maxTurns} | Speaker: ${nextSpeaker}`);
      const { aLog, bLog, mLog } = buildContext();

      const userPromptParts: string[] = [];
      userPromptParts.push(`Turn ${turn}/${maxTurns}`);
      if (mLog) {
        userPromptParts.push('MEDIATOR NOTES:');
        userPromptParts.push(mLog);
      }
      userPromptParts.push('A LOG:');
      userPromptParts.push(aLog || '(empty)');
      userPromptParts.push('B LOG:');
      userPromptParts.push(bLog || '(empty)');

      const isFirst = transcriptA.length === 0 && transcriptB.length === 0;
      if (isFirst) {
        userPromptParts.push('초기 제안: 현실적인 4지선다 문제 1개를 제안하라.');
      } else {
        userPromptParts.push('기존 로그를 바탕으로 문제를 개선하거나 반박하라.');
        userPromptParts.push('합의가 가능하면 CONSENSUS_CALL_JUDGE + FINAL_PROPOSAL 블록을 출력하라.');
      }

      if (nextSpeaker === 'A') {
        console.log('[Orchestrator] Starting A turn');
        const aTurn = await this.streamWithContinuation({
          model: params.models.debaterA,
          messages: [
            { role: 'system', content: debaterSystemPrompt('A', params.domain, params.difficulty) },
            { role: 'user', content: userPromptParts.join('\n') },
          ],
          temperature: 0.55,
          max_tokens: 1100,
          onDelta: (d) => hooks.onDebaterDelta?.('A', d),
        });
        console.log('[Orchestrator] A turn finished');
        transcriptA.push(aTurn.text);
        finalProposal = finalProposal || tryExtractFinalProposal(aTurn.text);
        console.log(`[Orchestrator] A turn done. finalProposal=${!!finalProposal}`);
        await hooks.onTurnFinished?.('A', aTurn.text);
        nextSpeaker = 'B';
      } else {
        console.log('[Orchestrator] Starting B turn');
        const bTurn = await this.streamWithContinuation({
          model: params.models.debaterB,
          messages: [
            { role: 'system', content: debaterSystemPrompt('B', params.domain, params.difficulty) },
            { role: 'user', content: userPromptParts.join('\n') },
          ],
          temperature: 0.55,
          max_tokens: 1100,
          onDelta: (d) => hooks.onDebaterDelta?.('B', d),
        });
        console.log('[Orchestrator] B turn finished');
        transcriptB.push(bTurn.text);
        finalProposal = finalProposal || tryExtractFinalProposal(bTurn.text);
        console.log(`[Orchestrator] B turn done. finalProposal=${!!finalProposal}`);
        await hooks.onTurnFinished?.('B', bTurn.text);
        nextSpeaker = 'A';
      }

      if (finalProposal) break;

      if (turn % 3 === 0) {
        console.log('[Orchestrator] Starting mediator (turn=', turn, ')');
        const { aLog: a2, bLog: b2, mLog: m2 } = buildContext();
        const mediator = await this.streamWithContinuation({
          model: params.models.judge,
          messages: [
            { role: 'system', content: mediatorSystemPrompt(params.domain, params.difficulty) },
            {
              role: 'user',
              content: [
                '지금까지 토론을 중재하라.',
                '출력은 텍스트로만 작성하라.',
                'A/B가 다음 턴에서 FINAL_PROPOSAL 합의에 도달하도록 구체적 지시를 포함하라.',
                '',
                'A LOG:',
                a2 || '(empty)',
                '',
                'B LOG:',
                b2 || '(empty)',
                '',
                'MEDIATOR NOTES SO FAR:',
                m2 || '(none)',
              ].join('\n'),
            },
          ],
          temperature: 0.2,
          max_tokens: 900,
          onDelta: (d) => hooks.onMediatorDelta?.(d),
        });
        console.log('[Orchestrator] Mediator finished');
        mediatorNotes.push(mediator.text);
        console.log(`[Orchestrator] Mediator turn done (turn=${turn}).`);
        await hooks.onTurnFinished?.('Mediator', mediator.text);
      }
    }

    const debateACombined = transcriptA.join('\n\n');
    const debateBCombined = transcriptB.join('\n\n');
    const mediatorNotesCombined = mediatorNotes.join('\n\n');

    console.log('[Orchestrator] Starting judge');
    const judge = await this.streamWithContinuation({
      model: params.models.judge,
      messages: [
        { role: 'system', content: judgeSystemPrompt(params.domain, params.difficulty) },
        {
          role: 'user',
          content: judgeUserPromptWithContext({
            debateA: debateACombined,
            debateB: debateBCombined,
            finalProposal: finalProposal || undefined,
            mediatorNotes: mediatorNotesCombined || undefined,
          }),
        },
      ],
      temperature: 0.2,
      // configurable judge token budget (raise if models permit)
      max_tokens: Number(process.env.JUDGE_MAX_TOKENS || '8000'), // increased default token budget (do NOT shorten prompts)
      maxContinuations: Number(process.env.JUDGE_MAX_CONTINUATIONS || '5'),
      onDelta: (d) => hooks.onJudgeDelta?.(d),
    });
    console.log('[Orchestrator] Judge finished (finishReason=' + (judge.finishReason || 'none') + ')');
    await hooks.onTurnFinished?.('Judge', judge.text);

    // use a mutable string — we may force a non-stream regeneration if the stream was truncated
    let judgeText = judge.text.trim();

    // If the stream ended because of length OR the extracted JSON looks incomplete,
    // immediately retry a non-streamed judge call with a larger token budget. This
    // prevents relying on post‑hoc salvage for truncated outputs (root-cause fix).
    try {
      const extracted = this.extractFirstJsonObject(judgeText || '');
      const looksIncomplete = !extracted || extracted.trim().slice(-1) !== '}';
      if (judge.finishReason === 'length' || looksIncomplete) {
        console.warn('[Orchestrator] judge stream looks truncated — performing forced non-stream regeneration');
        try {
          // write truncation diagnostic (separate log) so we can alert/monitor frequency
          try {
            const truncPath = require('path').join(process.env.DATASET_OUT_DIR || 'datasets', 'judge_truncation.log');
            const info = JSON.stringify({ ts: new Date().toISOString(), finishReason: judge.finishReason || null, len: judgeText.length }) + '\n';
            require('fs').appendFileSync(truncPath, info, 'utf8');
          } catch (logErr) {
            /* best-effort */
          }

          const regen = await this.llm.chatOnce({
            model: params.models.judge,
            messages: [
              { role: 'system', content: judgeSystemPrompt(params.domain, params.difficulty) },
              {
                role: 'user',
                content:
                  'IMPORTANT: Output ONLY a single, compact, valid JSON object that exactly matches the schema. ' +
                  'Do NOT include any explanations, markdown, or extra text. Keep `explanation` to 1–2 short sentences.\n\n' +
                  judgeUserPromptWithContext({
                    debateA: debateACombined,
                    debateB: debateBCombined,
                    finalProposal: finalProposal || undefined,
                    mediatorNotes: mediatorNotesCombined || undefined,
                  }),
              },
            ],
            temperature: 0.0,
            max_tokens: Number(process.env.JUDGE_REGEN_MAX_TOKENS || '8000'), // larger regen budget to avoid truncation
          });
          judgeText = (this.extractFirstJsonObject(regen.text) || regen.text).trim();
          console.log('[Orchestrator] forced regeneration returned', judgeText.length, 'chars');
        } catch (e) {
          console.warn('[Orchestrator] forced regeneration failed:', (e as any)?.message || e);
          // fall through to diagnostic/salvage paths
        }
      }
    } catch (e) {
      console.warn('[Orchestrator] pre-parse truncation check failed:', (e as any)?.message || e);
    }

    // Diagnostic logging for malformed/partial judge outputs
    try {
      const diagPath = require('path').join(process.env.DATASET_OUT_DIR || 'datasets', 'judge_diagnostics.log');
      const snippet = judgeText.slice(0, 800).replace(/\n/g, ' ');
      const line = JSON.stringify({ ts: new Date().toISOString(), finishReason: judge.finishReason || null, len: judgeText.length, snippet }) + '\n';
      require('fs').appendFileSync(diagPath, line, 'utf8');
    } catch (e) {
      console.warn('Failed to write judge diagnostics log', (e as any)?.message || e);
    }

    let envelope: JudgeEnvelope;
    try {
      envelope = JSON.parse(judgeText);
    } catch {
      // First attempt: repair using the repairJudgeJson helper (LLM-based + extraction)
      const repaired = await this.repairJudgeJson(params, judgeText);
      if (repaired) {
        envelope = repaired;
      } else {
        // Second attempt: ask the judge model to re-evaluate the debates and produce the JSON again
        try {
          console.log('[Orchestrator] judge JSON invalid - attempting regeneration via judge model');
          const regen = await this.llm.chatOnce({
            model: params.models.judge,
            messages: [
              { role: 'system', content: judgeSystemPrompt(params.domain, params.difficulty) },
              {
                role: 'user',
                content: judgeUserPromptWithContext({
                  debateA: debateACombined,
                  debateB: debateBCombined,
                  finalProposal: finalProposal || undefined,
                  mediatorNotes: mediatorNotesCombined || undefined,
                }),
              },
            ],
            temperature: 0.0,
            max_tokens: 1600,
          });
          const extracted = this.extractFirstJsonObject(regen.text || '');
          const candidate = extracted ? extracted : regen.text;
          envelope = JSON.parse(candidate.trim()) as JudgeEnvelope;
          console.log('[Orchestrator] judge regeneration succeeded');
        } catch (regenErr) {
          console.warn('[Orchestrator] judge regeneration failed:', (regenErr as any)?.message || regenErr);

          // Defensive salvage attempt BEFORE persisting as `judge_invalid_json`.
          try {
            const salvaged = salvageMalformedJudgeRaw(judgeText || '');
            if (salvaged && salvaged.verdict === 'PASS' && salvaged.sample) {
              // coerce score
              const scoreVal = typeof salvaged.score === 'number' ? salvaged.score : Number(salvaged.score);
                if (!Number.isNaN(scoreVal) && scoreVal >= 0.90) {
                // build DatasetSample same as normal acceptance flow
                const id = crypto.randomUUID();
                const sample = {
                  id,
                  domain: salvaged.sample.domain,
                  difficulty: salvaged.sample.difficulty,
                  question_type: 'mcq_single',
                  question: salvaged.sample.question,
                  choices: salvaged.sample.choices,
                  answer: salvaged.sample.answer,
                  explanation: salvaged.sample.explanation || '',
                  tags: salvaged.sample.tags ?? [],
                  source: {
                    method: 'discord_debate',
                    models: { debater_a: params.models.debaterA, debater_b: params.models.debaterB, judge: params.models.judge },
                    created_at: params.createdAtIso,
                    discord: params.discord,
                  },
                  quality: { judge_score: scoreVal, checks: { judge_pass: true } },
                } as any;

                const parsed = DatasetSampleSchema.safeParse(sample);
                if (parsed.success) {
                  await this.storage.appendAccepted(sample as any);
                  envelope = { verdict: 'PASS', score: scoreVal, reasons: salvaged.reasons || [], sample: salvaged.sample } as any;
                  return { accepted: true, sample, envelope, debateA: debateACombined, debateB: debateBCombined };
                }
              }
            }
          } catch (salvageErr) {
            console.warn('[Orchestrator] salvage-before-reject failed:', (salvageErr as any)?.message || salvageErr);
          }

          // final fallback: persist as invalid JSON (unchanged behavior)
          envelope = { verdict: 'REJECT', score: 0, reasons: ['judge_invalid_json'] };
          await this.storage.appendRejected({
            type: 'judge_invalid_json',
            raw: judgeText,
            domain: params.domain,
            difficulty: params.difficulty,
          });
          return { accepted: false, envelope, debateA: debateACombined, debateB: debateBCombined };
        }
      }
    }

    if (envelope.verdict !== 'PASS' || !envelope.sample) {
      await this.storage.appendRejected({
        type: 'rejected_by_judge',
        envelope,
        domain: params.domain,
        difficulty: params.difficulty,
      });
      return { accepted: false, envelope, debateA: debateACombined, debateB: debateBCombined };
    }

    // Normalize score: accept numeric strings (e.g. "0.92") coming from some Judges
    if (typeof envelope.score !== 'number') {
      const coerced = Number((envelope as any).score);
      if (!Number.isNaN(coerced)) {
        console.log('[Orchestrator] Coercing judge score from', typeof (envelope as any).score, 'to number:', coerced);
        (envelope as any).score = coerced;
      }
    }

    if (typeof envelope.score !== 'number' || envelope.score < 0.90) {
      await this.storage.appendRejected({
        type: 'low_score',
        envelope,
        // include precise score info for debugging
        rejectedScore: { value: (envelope as any).score, typeof: typeof (envelope as any).score },
        domain: params.domain,
        difficulty: params.difficulty,
      });
      return { accepted: false, envelope, debateA: debateACombined, debateB: debateBCombined };
    }

    const id = crypto.randomUUID();

    const sample: DatasetSample = {
      id,
      domain: envelope.sample.domain,
      difficulty: envelope.sample.difficulty,
      question_type: envelope.sample.question_type ?? 'mcq_single',
      environment: envelope.sample.environment ?? undefined,
      question: envelope.sample.question,
      scenario: envelope.sample.scenario ?? undefined,
      choices: envelope.sample.choices,
      answer: envelope.sample.answer,
      explanation: envelope.sample.explanation,
      reasoning_trace: envelope.sample.reasoning_trace ?? undefined,
      action_sequence: envelope.sample.action_sequence ?? undefined,
      distractor_analysis: envelope.sample.distractor_analysis ?? undefined,
      tags: envelope.sample.tags ?? [],
      learning_objective: envelope.sample.learning_objective ?? undefined,
      prerequisite_knowledge: envelope.sample.prerequisite_knowledge ?? [],
      related_topics: envelope.sample.related_topics ?? [],
      source: {
        method: 'discord_debate',
        models: {
          debater_a: params.models.debaterA,
          debater_b: params.models.debaterB,
          judge: params.models.judge,
        },
        created_at: params.createdAtIso,
        version: '2.0',
        discord: params.discord,
      },
      quality: {
        judge_score: envelope.score,
        reasoning_depth_score: envelope.dimension_scores?.reasoning_depth ?? undefined,
        distractor_quality_score: envelope.dimension_scores?.distractor_quality ?? undefined,
        practical_relevance_score: envelope.dimension_scores?.realism ?? undefined,
        checks: {
          judge_pass: true,
        },
      },
    };

    const parsed = DatasetSampleSchema.safeParse(sample);
    if (!parsed.success) {
      await this.storage.appendRejected({ type: 'schema_invalid', errors: parsed.error.errors, sample });
      return { accepted: false, envelope, debateA: debateACombined, debateB: debateBCombined };
    }

    const single = validateSingleCorrect(sample);
    if (!single.ok) {
      await this.storage.appendRejected({ type: 'validation_failed', reason: single.reason, sample });
      return { accepted: false, envelope, debateA: debateACombined, debateB: debateBCombined };
    }

    const hash = this.storage.computeHash(sample);
    if (this.storage.isDuplicate(hash)) {
      await this.storage.appendRejected({ type: 'duplicate', hash, sample });
      return { accepted: false, envelope, debateA: debateACombined, debateB: debateBCombined };
    }

    await this.storage.appendAccepted(sample);
    return { accepted: true, sample, envelope, debateA: debateACombined, debateB: debateBCombined };
  }
}
