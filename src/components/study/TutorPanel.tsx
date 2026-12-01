/**
 * Painel do tutor: as mensagens (dicas, explicações, feedback) e os botões de ajuda.
 * Em telas largas fica fixo ao lado do vídeo/pergunta, para o aluno não precisar rolar até o fim;
 * no celular aparece embaixo do conteúdo.
 */
import { BookOpenText, Lightbulb } from "lucide-react";
import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { TutorBubble } from "@/state/StudySession";
import { TutorBubbles } from "./TutorBubbles";

interface TutorPanelProps {
  bubbles: TutorBubble[];
  /** Mostra «Pedir dica» (só durante a verificação). */
  canHint: boolean;
  hintDisabled: boolean;
  hintStep: number;
  /** Mostra os botões de ajuda (some no resumo da aula). */
  showActions: boolean;
  onHint: () => void;
  onExplain: () => void;
  className?: string;
}

export function TutorPanel({ bubbles, canHint, hintDisabled, hintStep, showActions, onHint, onExplain, className }: TutorPanelProps) {
  const listRef = useRef<HTMLDivElement>(null);

  // Mensagem nova → rola a conversa até ela (só dentro do painel).
  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [bubbles.length]);

  return (
    <aside
      aria-label="Tutor"
      className={cn(
        "flex flex-col rounded-2xl border border-border bg-secondary/40 p-3",
        "lg:sticky lg:top-4 lg:max-h-[calc(100dvh-3.5rem-2rem)]",
        className,
      )}
    >
      <p className="mb-2 flex items-center gap-2 px-1 text-xs font-bold text-muted-foreground">
        <span aria-hidden className="size-2 rounded-full bg-success" /> Tutor
      </p>
      <div ref={listRef} className="min-h-0 flex-1 overflow-y-auto px-1 pb-1">
        {bubbles.length > 0 ? (
          <TutorBubbles bubbles={bubbles} />
        ) : (
          <p className="py-4 text-center text-sm text-muted-foreground">Precisa de ajuda? Peça uma dica ou uma explicação.</p>
        )}
      </div>
      {showActions && (
        <div className="mt-3 flex flex-wrap gap-2 border-t border-border pt-3">
          {canHint && (
            <Button variant="tile" disabled={hintDisabled} onClick={onHint}>
              <Lightbulb />
              Pedir dica {hintStep > 0 && `(${hintStep}/4)`}
            </Button>
          )}
          <Button variant="tile" onClick={onExplain}>
            <BookOpenText />
            Pedir explicação
          </Button>
        </div>
      )}
    </aside>
  );
}
