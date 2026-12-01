/**
 * Modelo do aluno — funções puras, fáceis de ler e testar.
 * Nenhuma função aqui acessa React, localStorage ou o tutor.
 */
import { CONCEPTS, CONCEPT_ORDER, type Area, type ConceptCode, type Concept } from "@/data/concepts";
import { MOTIVATION_BY_ID, type DailyMinutes, type StudentProfile } from "@/data/studentGoals";

export type Scores = Record<ConceptCode, number>;

/** Eventos que alteram (ou não) a pontuação de uma aula. */
export type ScoreEvent =
  | "diagnostico_correta"
  | "diagnostico_errada"
  | "correta_primeira"
  | "correta_apos_dica"
  | "errada_apos_dica"
  | "pedido_ajuda"
  | "pedido_explicacao";

/** Tabela de variação de pontos por evento. */
export const SCORE_DELTAS: Record<ScoreEvent, number> = {
  diagnostico_correta: 25,
  diagnostico_errada: 0,
  correta_primeira: 15,
  correta_apos_dica: 7,
  errada_apos_dica: -5,
  pedido_ajuda: 0,
  pedido_explicacao: 0,
};

export const MIN_SCORE = 0;
export const MAX_SCORE = 100;
/** Pontuação mínima dos pré-requisitos para liberar uma aula. */
export const PREREQ_THRESHOLD = 50;

export type Level = "basico" | "medio" | "avancado";

export function clampScore(value: number): number {
  return Math.min(MAX_SCORE, Math.max(MIN_SCORE, Math.round(value)));
}

/** Aplica um evento à pontuação e devolve a nova pontuação (sempre entre 0 e 100). */
export function applyScoreEvent(score: number, event: ScoreEvent): number {
  return clampScore(score + SCORE_DELTAS[event]);
}

/** Atualiza o mapa de pontuações para uma aula e devolve { scores, delta } com a variação real. */
export function updateConceptScore(
  scores: Scores,
  code: ConceptCode,
  event: ScoreEvent,
): { scores: Scores; delta: number } {
  const before = scores[code] ?? 0;
  const after = applyScoreEvent(before, event);
  return { scores: { ...scores, [code]: after }, delta: after - before };
}

/** Pontuação a partir da qual a aula é considerada dominada (Avançado). */
export const MASTERY_THRESHOLD = 70;

/** Básico (< 30), Médio (30–69), Avançado (≥ 70, dominado). */
export function getLevel(score: number): Level {
  if (score >= MASTERY_THRESHOLD) return "avancado";
  if (score >= 30) return "medio";
  return "basico";
}

export function isMastered(score: number): boolean {
  return getLevel(score) === "avancado";
}

export const LEVEL_LABEL: Record<Level, string> = {
  basico: "Básico",
  medio: "Médio",
  avancado: "Avançado",
};

/** Todas as pontuações começam em 0. */
export function initialScores(): Scores {
  return Object.fromEntries(CONCEPT_ORDER.map((c) => [c, 0])) as Scores;
}

/** Calcula as pontuações após o diagnóstico (acerto +25, erro 0). */
export function scoresFromDiagnostic(
  results: { conceptCode: ConceptCode; correct: boolean }[],
  base: Scores = initialScores(),
): Scores {
  return results.reduce<Scores>(
    (acc, r) =>
      updateConceptScore(acc, r.conceptCode, r.correct ? "diagnostico_correta" : "diagnostico_errada").scores,
    { ...base },
  );
}

/** Uma aula está disponível se todos os pré-requisitos diretos têm pontuação ≥ 50. */
export function isUnlocked(concept: Concept, scores: Scores): boolean {
  return concept.prereqs.every((p) => (scores[p] ?? 0) >= PREREQ_THRESHOLD);
}

/**
 * Próxima aula a ensinar:
 * entre as não dominadas e liberadas, a de menor nível no grafo;
 * desempate pelas aulas prioritárias (objetivo do aluno), depois pela menor pontuação
 * e depois pela ordem dos códigos.
 * Retorna null se não houver nenhuma candidata.
 */
export function selectNextConcept(
  scores: Scores,
  concepts: Concept[] = CONCEPTS,
  priority: ConceptCode[] = [],
): ConceptCode | null {
  const order = (code: ConceptCode) => CONCEPT_ORDER.indexOf(code);
  const prio = (code: ConceptCode) => (priority.includes(code) ? 0 : 1);
  const candidates = concepts
    .filter((c) => !isMastered(scores[c.code] ?? 0) && isUnlocked(c, scores))
    .sort(
      (a, b) =>
        a.level - b.level ||
        prio(a.code) - prio(b.code) ||
        (scores[a.code] ?? 0) - (scores[b.code] ?? 0) ||
        order(a.code) - order(b.code),
    );
  return candidates[0]?.code ?? null;
}

/** Meta do dia escolhida pelo aluno. "auto" = o app escolhe. */
export type StudyGoal = "a1" | "a2" | "auto";

export const GOAL_LABEL: Record<StudyGoal, string> = {
  a1: "Nível A1 · primeiros passos",
  a2: "Nível A2 · conversas do dia a dia",
  auto: "O app escolhe por mim",
};

/** Áreas do grafo cobertas por cada meta (null = todas). */
export const GOAL_AREAS: Record<StudyGoal, Area[] | null> = {
  a1: ["A1"],
  a2: ["A2"],
  auto: null,
};

/**
 * Próxima aula respeitando a meta do dia: aplica a regra geral só dentro das áreas da meta.
 * Se nenhuma aula da área estiver disponível, usa a regra geral e marca fallback = true.
 */
export function selectNextConceptForGoal(
  scores: Scores,
  goal: StudyGoal,
  concepts: Concept[] = CONCEPTS,
  priority: ConceptCode[] = [],
): { code: ConceptCode | null; fallback: boolean } {
  const areas = GOAL_AREAS[goal];
  if (!areas) return { code: selectNextConcept(scores, concepts, priority), fallback: false };
  const inArea = selectNextConcept(scores, concepts.filter((c) => areas.includes(c.area)), priority);
  if (inArea) return { code: inArea, fallback: false };
  return { code: selectNextConcept(scores, concepts, priority), fallback: true };
}

/** Aulas prioritárias para o objetivo do aluno (nenhuma se ele ainda não respondeu). */
export function priorityConcepts(profile: StudentProfile | null): ConceptCode[] {
  return profile ? MOTIVATION_BY_ID[profile.motivation].concepts : [];
}

/**
 * «Meta do dia» sugerida pelo nível que o aluno quer atingir.
 * Quem quer A2 mas ainda não liberou nenhuma aula A2 recebe a sugestão A1.
 */
export function suggestedStudyGoal(profile: StudentProfile | null, scores: Scores, concepts: Concept[] = CONCEPTS): StudyGoal {
  if (!profile) return "auto";
  if (profile.target === "a2" && !concepts.some((c) => c.area === "A2" && isUnlocked(c, scores))) return "a1";
  return profile.target;
}

/** Resultado de uma resposta na verificação. */
export type AnswerResult = "correta" | "errada";

/**
 * Evento de pontuação para uma resposta.
 * Correta sem ajuda = +15; correta depois de dica ou da mini-aula = +7.
 * Erro sem nenhuma ajuda antes = 0 (sem evento); erro depois de ajuda/mini-aula = −5.
 */
export function eventForAnswer(result: AnswerResult, afterHelp: boolean): ScoreEvent | null {
  if (result === "correta") return afterHelp ? "correta_apos_dica" : "correta_primeira";
  return afterHelp ? "errada_apos_dica" : null;
}

/** Como o aluno chegou (ou não) à resposta de cada pergunta da aula. */
export type QuestionOutcome = "primeira" | "com_ajuda" | "ensinado" | "errou";

export const OUTCOME_LABEL: Record<QuestionOutcome, string> = {
  primeira: "Acertou de primeira",
  com_ajuda: "Acertou com ajuda",
  ensinado: "Aprendeu com a mini-aula",
  errou: "Ainda precisa revisar",
};

/** A aula foi aprendida se nenhuma pergunta terminou em erro. */
export function lessonLearned(outcomes: QuestionOutcome[]): boolean {
  return outcomes.length > 0 && outcomes.every((o) => o !== "errou");
}

/** Meta diária de pontos padrão (aluno que ainda não disse quanto tempo tem). */
export const DAILY_POINTS_GOAL = 20;

/** Pontos por dia para cada tempo disponível (uma aula completa vale até 45). */
export const DAILY_POINTS_BY_MINUTES: Record<DailyMinutes, number> = { 5: 10, 10: 20, 20: 40 };

export function dailyPointsGoal(profile: StudentProfile | null): number {
  return profile ? DAILY_POINTS_BY_MINUTES[profile.minutesPerDay] : DAILY_POINTS_GOAL;
}

/** Moedas da sessão: floor(pontos ganhos / 5) + 1 moeda a cada 10 min de foco (máx. 3). */
export function computeSessionCoins(scoreGained: number, activeMs: number): {
  fromScore: number;
  fromTime: number;
  total: number;
} {
  const fromScore = Math.max(0, Math.floor(scoreGained / 5));
  const fromTime = Math.min(3, Math.floor(activeMs / (10 * 60 * 1000)));
  return { fromScore, fromTime, total: fromScore + fromTime };
}
