/**
 * Formulário inicial: os objetivos do aluno (motivação, tempo por dia e nível desejado),
 * depois o diagnóstico (perguntas de múltipla escolha, uma por tela)
 * e no fim um resumo com a pontuação inicial de cada conceito.
 */
import { ArrowRight, Check, Sparkles } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { APP_NAME } from "@/config/app";
import { CONCEPTS, CONCEPT_BY_CODE } from "@/data/concepts";
import { DIAGNOSTIC_QUESTIONS } from "@/data/diagnostic";
import {
  DAILY_MINUTES_OPTIONS,
  MOTIVATION_BY_ID,
  MOTIVATIONS,
  TARGET_OPTIONS,
  type StudentProfile,
} from "@/data/studentGoals";
import { cn } from "@/lib/utils";
import { dailyPointsGoal, scoresFromDiagnostic } from "@/lib/studentModel";
import { useAppState, type DiagnosticResult } from "@/state/AppState";
import { BrandMark } from "./AppShell";
import { LevelPill, ScoreBar } from "./LevelIcon";

export function Diagnostic() {
  const { data, completeDiagnostic } = useAppState();
  const [step, setStep] = useState<"intro" | "goals" | "quiz" | "summary">("intro");
  // Ao refazer o diagnóstico, as respostas anteriores já vêm marcadas.
  const [profile, setProfile] = useState<Partial<StudentProfile>>(data.profile ?? {});
  const [index, setIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [results, setResults] = useState<DiagnosticResult[]>([]);

  const total = DIAGNOSTIC_QUESTIONS.length;
  const current = DIAGNOSTIC_QUESTIONS[index] ?? DIAGNOSTIC_QUESTIONS[0];

  function answer() {
    if (selected === null || !current) return;
    const next = [...results, { conceptCode: current.conceptCode, correct: selected === current.correctIndex }];
    setResults(next);
    setSelected(null);
    if (index + 1 < total) setIndex(index + 1);
    else setStep("summary");
  }

  if (!current) return null;

  return (
    <div className="min-h-dvh px-4 py-6 sm:py-10">
      <div className="mx-auto flex max-w-xl flex-col gap-6">
        <BrandMark />

        {step === "intro" && (
          <section className="surface-card animate-pop-in p-6 sm:p-8">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-olive-soft px-3 py-1 text-xs font-semibold text-accent-foreground">
              <Sparkles className="size-3.5" /> Diagnóstico inicial
            </span>
            <h1 className="mt-4 text-3xl font-extrabold sm:text-4xl">¡Bienvenido! Vamos ver o que você já sabe.</h1>
            <p className="mt-3 text-muted-foreground">
              Primeiro, 3 perguntas sobre os seus objetivos. Depois, {total} perguntas rápidas de espanhol (nível A1 e A2).
              Não vale nota e tudo bem não saber: o {APP_NAME} usa suas respostas para escolher por qual aula você começa.
            </p>
            <Button variant="hero" size="xl" className="mt-6 w-full sm:w-auto" onClick={() => setStep("goals")}>
              Começar <ArrowRight />
            </Button>
          </section>
        )}

        {step === "goals" && <Goals profile={profile} onChange={setProfile} onNext={() => setStep("quiz")} />}

        {step === "quiz" && (
          <section key={index} className="surface-card animate-bubble-in p-6 sm:p-8">
            <div className="flex items-center justify-between text-sm font-semibold text-muted-foreground">
              <span>
                Pergunta {index + 1} de {total}
              </span>
              <span className="rounded-full bg-secondary px-2 py-0.5 text-xs">{CONCEPT_BY_CODE[current.conceptCode].name}</span>
            </div>
            <div className="mt-3 h-2.5 overflow-hidden rounded-full bg-muted">
              <div
                className="h-full rounded-full bg-warm-gradient transition-all duration-500"
                style={{ width: `${((index + 1) / total) * 100}%` }}
              />
            </div>
            {current.text && (
              <p className="mt-5 whitespace-pre-line rounded-lg bg-secondary p-4 text-base leading-relaxed" lang="es">{current.text}</p>
            )}
            <h2 lang="es" className="mt-6 text-2xl font-bold leading-snug">{current.prompt}</h2>
            <div className="mt-5 flex flex-col gap-3" role="radiogroup">
              {current.options.map((opt, i) => {
                const active = selected === i;
                return (
                  <Button variant="outline"
                    key={opt}
                    role="radio"
                    aria-checked={active}
                    onClick={() => setSelected(i)}
                    className={cn(
                      "h-auto whitespace-normal flex min-h-14 items-center gap-3 rounded-2xl border-2 px-4 py-3 text-left text-base font-medium transition-all",
                      active
                        ? "border-primary bg-primary-soft shadow-soft"
                        : "border-border bg-card hover:border-primary/40",
                    )}
                  >
                    <span
                      className={cn(
                        "flex size-8 shrink-0 items-center justify-center rounded-full font-display text-sm font-bold",
                        active ? "bg-primary text-primary-foreground" : "bg-secondary text-secondary-foreground",
                      )}
                    >
                      {String.fromCharCode(65 + i)}
                    </span>
                    {opt}
                  </Button>
                );
              })}
            </div>
            <Button variant="hero" size="xl" className="mt-6 w-full" disabled={selected === null} onClick={answer}>
              Responder
            </Button>
          </section>
        )}

        {step === "summary" && isComplete(profile) && (
          <Summary results={results} profile={profile} onStart={() => completeDiagnostic(results, profile)} />
        )}
      </div>
    </div>
  );
}

function isComplete(p: Partial<StudentProfile>): p is StudentProfile {
  return Boolean(p.motivation && p.minutesPerDay && p.target);
}

function Goals({
  profile,
  onChange,
  onNext,
}: {
  profile: Partial<StudentProfile>;
  onChange: (p: Partial<StudentProfile>) => void;
  onNext: () => void;
}) {
  return (
    <section className="surface-card animate-bubble-in p-6 sm:p-8">
      <h1 className="text-2xl font-extrabold sm:text-3xl">Seus objetivos</h1>
      <p className="mt-2 text-muted-foreground">Com isso a gente escolhe a ordem das aulas e a sua meta do dia. Dá para refazer depois.</p>

      <GoalQuestion
        title="Por que você quer aprender espanhol?"
        options={MOTIVATIONS.map((m) => ({ value: m.id, label: m.label, description: m.description }))}
        value={profile.motivation}
        onSelect={(motivation) => onChange({ ...profile, motivation })}
      />
      <GoalQuestion
        title="Quanto tempo você tem por dia?"
        options={DAILY_MINUTES_OPTIONS.map((o) => ({ value: o.minutes, label: o.label, description: o.description }))}
        value={profile.minutesPerDay}
        onSelect={(minutesPerDay) => onChange({ ...profile, minutesPerDay })}
      />
      <GoalQuestion
        title="Aonde você quer chegar?"
        options={TARGET_OPTIONS.map((o) => ({ value: o.id, label: o.label, description: o.description }))}
        value={profile.target}
        onSelect={(target) => onChange({ ...profile, target })}
      />

      <Button variant="hero" size="xl" className="mt-8 w-full" disabled={!isComplete(profile)} onClick={onNext}>
        Continuar para o diagnóstico <ArrowRight />
      </Button>
    </section>
  );
}

function GoalQuestion<T extends string | number>({
  title,
  options,
  value,
  onSelect,
}: {
  title: string;
  options: { value: T; label: string; description: string }[];
  value: T | undefined;
  onSelect: (value: T) => void;
}) {
  return (
    <fieldset className="mt-6">
      <legend className="text-base font-bold">{title}</legend>
      <div className="mt-3 grid gap-2 sm:grid-cols-2" role="radiogroup" aria-label={title}>
        {options.map((opt) => {
          const active = value === opt.value;
          return (
            <Button
              variant="outline"
              key={opt.value}
              role="radio"
              aria-checked={active}
              onClick={() => onSelect(opt.value)}
              className={cn(
                "h-auto whitespace-normal flex flex-col items-start gap-0.5 rounded-2xl border-2 px-4 py-3 text-left transition-all",
                active ? "border-primary bg-primary-soft shadow-soft" : "border-border bg-card hover:border-primary/40",
              )}
            >
              <span className="text-base font-semibold">{opt.label}</span>
              <span className="text-xs font-normal text-muted-foreground">{opt.description}</span>
            </Button>
          );
        })}
      </div>
    </fieldset>
  );
}

function Summary({ results, profile, onStart }: { results: DiagnosticResult[]; profile: StudentProfile; onStart: () => void }) {
  const scores = scoresFromDiagnostic(results);
  const correct = results.filter((r) => r.correct).length;
  return (
    <section className="surface-card animate-pop-in p-6 sm:p-8">
      <h1 className="text-3xl font-extrabold">¡Listo! Seu ponto de partida</h1>
      <p className="mt-2 text-muted-foreground">
        Você acertou <strong className="text-foreground">{correct} de {results.length}</strong>. Cada acerto vale 25 pontos
        na aula correspondente.
      </p>
      <p className="mt-2 text-muted-foreground">
        Objetivo: <strong className="text-foreground">{MOTIVATION_BY_ID[profile.motivation].label}</strong> · meta do dia de{" "}
        <strong className="text-foreground">{dailyPointsGoal(profile)} pontos</strong> ({profile.minutesPerDay} min).
      </p>
      <ul className="mt-6 flex flex-col gap-3">
        {CONCEPTS.map((c) => {
          const r = results.find((result) => result.conceptCode === c.code);
          const score = scores[c.code];
          return (
            <li key={c.code} className="rounded-2xl border border-border bg-background/60 p-3">
              <div className="flex items-center justify-between gap-3">
                <div className="flex min-w-0 items-center gap-2">
                  <span className="rounded-md bg-ocean-soft px-1.5 py-0.5 font-display text-xs font-bold text-ocean">{c.code}</span>
                  <span className="truncate text-sm font-semibold">{c.name}</span>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  {r?.correct && <Check className="size-4 text-success" />}
                  <span className="font-display text-sm font-bold tabular-nums">{score}</span>
                </div>
              </div>
              <div className="mt-2 flex items-center gap-3">
                <ScoreBar score={score} />
                <LevelPill score={score} />
              </div>
            </li>
          );
        })}
      </ul>
      <Button variant="hero" size="xl" className="mt-6 w-full" onClick={onStart}>
        Começar a estudar <ArrowRight />
      </Button>
    </section>
  );
}
