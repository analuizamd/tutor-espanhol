/**
 * Objetivos do aluno, perguntados no formulário inicial (antes do diagnóstico).
 * - motivação: por que quer aprender → aulas que vêm primeiro (entre as do mesmo nível no grafo)
 * - tempo por dia → meta diária de pontos (ver dailyPointsGoal em src/lib/studentModel.ts)
 * - nível que quer atingir → «Meta do dia» sugerida
 */
import type { ConceptCode } from "./concepts";

export type Motivation = "viagem" | "trabalho" | "estudos" | "pessoas";
export type DailyMinutes = 5 | 10 | 20;
export type TargetLevel = "a1" | "a2";

export interface StudentProfile {
  motivation: Motivation;
  minutesPerDay: DailyMinutes;
  target: TargetLevel;
}

export interface MotivationOption {
  id: Motivation;
  label: string;
  description: string;
  /** Completa a frase do tutor «Esta aula combina com o seu objetivo: …». */
  purposePt: string;
  /** Aulas que mais ajudam nesse objetivo. */
  concepts: ConceptCode[];
}

export const MOTIVATIONS: MotivationOption[] = [
  {
    id: "viagem", label: "Viagem", description: "Pedir comida, fazer compras, achar o caminho.",
    purposePt: "se virar bem na viagem",
    concepts: ["A1.4", "A2.1", "A2.2", "A2.5"],
  },
  {
    id: "trabalho", label: "Trabalho", description: "Apresentar-se, falar de números, horários e planos.",
    purposePt: "usar o espanhol no trabalho",
    concepts: ["A1.1", "A1.2", "A1.5", "A2.4"],
  },
  {
    id: "estudos", label: "Estudos ou intercâmbio", description: "Conhecer gente nova, contar a rotina e o fim de semana.",
    purposePt: "estudar ou fazer intercâmbio",
    concepts: ["A1.2", "A1.5", "A2.3", "A2.6"],
  },
  {
    id: "pessoas", label: "Amigos ou família", description: "Falar da família, contar o que fez e combinar programas.",
    purposePt: "conversar com amigos e família",
    concepts: ["A1.3", "A2.3", "A2.4", "A2.6"],
  },
];

export const MOTIVATION_BY_ID: Record<Motivation, MotivationOption> = Object.fromEntries(
  MOTIVATIONS.map((m) => [m.id, m]),
) as Record<Motivation, MotivationOption>;

export const DAILY_MINUTES_OPTIONS: { minutes: DailyMinutes; label: string; description: string }[] = [
  { minutes: 5, label: "5 minutos", description: "Leve: um pouco por dia." },
  { minutes: 10, label: "10 minutos", description: "Regular: uma aula por dia." },
  { minutes: 20, label: "20 minutos", description: "Intenso: mais de uma aula por dia." },
];

export const TARGET_OPTIONS: { id: TargetLevel; label: string; description: string }[] = [
  { id: "a1", label: "A1 · Iniciante", description: "Cumprimentar, apresentar-se, pedir algo, dizer as horas." },
  { id: "a2", label: "A2 · Básico", description: "Compras, direções, contar o passado, combinar planos." },
];
