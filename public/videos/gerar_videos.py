"""Gera os vídeos de conversa do Hola Tutor (ROTEIROS.md, "Opção A").

Para cada vídeo: áudio de cada fala (edge-tts), um quadro 1280x720 por fala,
MP4 H.264/AAC com cartão de título e cartão «Recuerda», legenda .vtt (uma por
fala, na ordem, com o texto exato) e capa .jpg.

Uso (da raiz do projeto):
    public/videos/.venv/bin/python public/videos/gerar_videos.py a1-02-origen
    public/videos/.venv/bin/python public/videos/gerar_videos.py            # todos
    public/videos/.venv/bin/python public/videos/gerar_videos.py a1-02-origen --so-quadros

A fonte das falas é o JSON do Apêndice de docs/videos/ROTEIROS.md.
Nada de legenda queimada: o único texto na tela é o cartão de título, os nomes
dos personagens e o cartão «Recuerda».
"""

import argparse
import asyncio
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import edge_tts

import arte

PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parent.parent
ROTEIROS = RAIZ / "docs" / "videos" / "ROTEIROS.md"
APP_CONFIG = RAIZ / "src" / "config" / "app.ts"
BUILD = PASTA / "build"

FPS = 30
TITULO_S = 2.5
FINAL_S = 1.5
PAUSA_S = 0.6  # silêncio entre o fim de uma fala e o início da próxima
ANTES_S = 0.15  # o quadro troca um pouco antes de a voz começar
TAXA_AUDIO = 48000

PROFE = "Profe Carmen"

# Gestos por fala (número da fala, a partir de 1), seguindo a direção de cena.
POSES = {
    "a1-01-saludos": {
        1: {"Profe Carmen": "acena"},
        2: {"Diego": "acena"},
        4: {"Diego": "aponta_si"},
        5: {"Lucía": "estende", "Diego": "estende"},
        7: {"Lucía": "joinha"},
        8: {"Diego": "acena"},
        9: {"Lucía": "acena"},
    },
    "a1-02-origen": {
        2: {"Valentina": "copo"},
        3: {"Valentina": "copo"},
        4: {"Valentina": "aponta_longe"},
        5: {"Valentina": "copo"},
        6: {"Valentina": "dedos"},
        7: {"Diego": "pouquinho"},
        8: {"Valentina": "celular"},
        9: {"Valentina": "celular"},
    },
    "a1-03-familia": {
        2: {"Lucía": "celular"},
        3: {"Lucía": "celular"},
        4: {"Lucía": "celular"},
        5: {"Lucía": "celular"},
        7: {"Lucía": "celular"},
    },
}

# Foto mostrada no celular, por fala (direção de cena «plano do celular»).
FOTOS = {
    "a1-03-familia": {2: "pablo", 3: "pablo", 4: "ana", 5: "luis"},
}

# Posição dos personagens no diálogo (centro x, altura) por quantidade de pessoas.
POSICOES = {
    1: [(640, 610)],
    2: [(430, 600), (850, 600)],
    3: [(320, 580), (640, 580), (960, 580)],
}
PE_Y = 705

# Cenas com as pessoas sentadas atrás de uma mesa: pés abaixo da tela e enquadramento mais perto.
ENQUADRAMENTO = {
    "a1-03-familia": {"pe_y": 830, "posicoes": [(370, 760), (910, 760)]},
}


def ler_roteiros():
    texto = ROTEIROS.read_text(encoding="utf-8")
    apendice = texto[texto.index("## Apêndice") :]
    bloco = re.search(r"```json\n(.*?)\n```", apendice, re.S).group(1)
    return json.loads(bloco)


def nome_app():
    return re.search(r'APP_NAME\s*=\s*"([^"]+)"', APP_CONFIG.read_text(encoding="utf-8")).group(1)


def rodar(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"Falhou: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r.stdout


def duracao(arquivo):
    saida = rodar(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                   "-of", "default=nw=1:nk=1", str(arquivo)])
    return float(saida.strip())


def quadros(segundos):
    return math.ceil(round(segundos * FPS, 6))


def tempo_vtt(s):
    ms = round(s * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    seg, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{seg:02d}.{ms:03d}"


# ---------------------------------------------------------------------------
# 1. Áudio
# ---------------------------------------------------------------------------


async def _tts(texto, voz, taxa, destino):
    await edge_tts.Communicate(texto, voz, rate=taxa).save(str(destino))


# O edge-tts deixa ~0,2 s de silêncio no início e ~1 s no fim: aparamos para a
# legenda bater com a voz e a pausa entre falas ser de fato PAUSA_S.
APARAR = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,"
          "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse")


def gerar_audio(video, pasta):
    """Áudio aparado de cada fala (com cache pelo texto+voz+velocidade). Devolve [(wav, duração)]."""
    saida = []
    for i, fala in enumerate(video["lines"], 1):
        chave = hashlib.sha1(f"{fala['voice']}|{video['speechRate']}|{fala['es']}".encode()).hexdigest()[:10]
        mp3 = pasta / f"fala{i:02d}-{chave}.mp3"
        wav = mp3.with_suffix(".wav")
        if not mp3.exists():
            print(f"  voz {i:02d} · {fala['speaker']}: {fala['es']}")
            asyncio.run(_tts(fala["es"], fala["voice"], video["speechRate"], mp3))
        if not wav.exists():
            rodar(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-af", APARAR,
                   "-ar", str(TAXA_AUDIO), "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
        saida.append((wav, duracao(wav)))
    return saida


# ---------------------------------------------------------------------------
# 2. Quadros
# ---------------------------------------------------------------------------


def elenco_da_cena(video):
    """Personagens do diálogo (sem a Profe), na ordem em que aparecem: esquerda -> direita."""
    nomes = []
    for fala in video["lines"]:
        if fala["speaker"] != PROFE and fala["speaker"] not in nomes:
            nomes.append(fala["speaker"])
    return nomes


def quadro_profe(video, pose, recuerda=False):
    base = arte.cenario_carmen().convert("RGBA")
    if recuerda:
        arte.colocar(base, arte.personagem(PROFE, pose, "D"), 250, 1010, 930)
        arte.cartao_recuerda(base, video["recuerda"])
        arte.etiqueta_nome(base, PROFE, 250, 630)
    else:
        arte.colocar(base, arte.personagem(PROFE, pose, "D"), 640, 1010, 930)
        arte.etiqueta_nome(base, PROFE, 640, 630)
    return base.convert("RGB")


def quadro_dialogo(video, fundo, frente, quem_fala, poses, foto=None):
    base = fundo.copy().convert("RGBA")
    nomes = elenco_da_cena(video)
    enq = ENQUADRAMENTO.get(video["id"], {})
    posicoes = enq.get("posicoes", POSICOES[len(nomes)])
    pe_y = enq.get("pe_y", PE_Y)
    topo_falante = None
    for nome, (cx, altura) in zip(nomes, posicoes):
        # o gesto usa o braço virado para o centro da cena
        lado = "D" if cx < 640 else "E"
        fala = nome == quem_fala
        h = altura if fala else altura * 0.94
        topo = arte.colocar(base, arte.personagem(nome, poses.get(nome, "parado"), lado),
                            cx, pe_y, h, destaque=fala)
        if fala:
            topo_falante = (cx, topo)
    if frente:
        base.alpha_composite(frente)
    if foto:
        arte.celular_com_foto(base, foto)
    cx, topo = topo_falante
    arte.etiqueta_nome(base, quem_fala, cx, max(16, topo - 74))
    return base.convert("RGB")


def gerar_quadros(video, pasta):
    if video["id"] not in arte.CENARIOS:
        raise NotImplementedError(f"Cenário ainda sem arte: {video['id']}")
    fundo = arte.CENARIOS[video["id"]]()
    frente = arte.FRENTES[video["id"]]() if video["id"] in arte.FRENTES else None
    poses = POSES.get(video["id"], {})
    fotos = FOTOS.get(video["id"], {})
    titulo = arte.cartao_titulo(video["titleCard"], nome_app())
    titulo.save(pasta / "00-titulo.png")
    arquivos = [pasta / "00-titulo.png"]
    n = len(video["lines"])
    for i, fala in enumerate(video["lines"], 1):
        p = poses.get(i, {})
        if fala["speaker"] == PROFE:
            img = quadro_profe(video, p.get(PROFE, "apresenta" if i == n else "parado"), recuerda=i == n)
        else:
            img = quadro_dialogo(video, fundo, frente, fala["speaker"], p, fotos.get(i))
        arq = pasta / f"{i:02d}.png"
        img.save(arq)
        arquivos.append(arq)
    final = arte.cartao_final(nome_app())
    final.save(pasta / "99-final.png")
    arquivos.append(pasta / "99-final.png")
    return arquivos, titulo


# ---------------------------------------------------------------------------
# 3. Montagem + 4. Legenda
# ---------------------------------------------------------------------------


def montar(video, audios, imagens, pasta, destino_mp4):
    """Calcula os tempos, monta a trilha de áudio e o MP4. Devolve [(início, fim)] por fala."""
    segmentos = []  # (imagem, nº de quadros, áudio ou None)
    cues = []
    t = quadros(TITULO_S)
    segmentos.append((imagens[0], quadros(TITULO_S), None))
    for (audio, dur), img in zip(audios, imagens[1:-1]):
        # ANTES_S do próximo segmento completa a pausa entre as falas
        n = quadros(ANTES_S + dur + PAUSA_S - ANTES_S)
        inicio = t / FPS + ANTES_S
        cues.append((inicio, inicio + dur))
        segmentos.append((img, n, audio))
        t += n
    segmentos.append((imagens[-1], quadros(FINAL_S), None))
    total = sum(n for _, n, _ in segmentos)

    # trilha de áudio: um WAV do tamanho exato de cada segmento
    wavs = []
    for k, (_, n, audio) in enumerate(segmentos):
        wav = pasta / f"seg{k:02d}.wav"
        seg = n / FPS
        if audio is None:
            cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                   f"anullsrc=r={TAXA_AUDIO}:cl=mono", "-t", f"{seg:.6f}"]
        else:
            atraso = round(ANTES_S * 1000)
            cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(audio), "-af",
                   f"aresample={TAXA_AUDIO},adelay={atraso}:all=1,apad", "-t", f"{seg:.6f}"]
        rodar(cmd + ["-ar", str(TAXA_AUDIO), "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
        wavs.append(wav)
    lista = pasta / "audio.txt"
    lista.write_text("".join(f"file '{w.name}'\n" for w in wavs))
    trilha = pasta / "trilha.wav"
    rodar(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
           "-c", "copy", str(trilha)])

    # vídeo: cada imagem por um número exato de quadros, depois concat
    entradas, filtros = [], []
    for k, (img, n, _) in enumerate(segmentos):
        entradas += ["-loop", "1", "-framerate", str(FPS), "-i", str(img)]
        filtros.append(f"[{k}:v]trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv420p[v{k}]")
    fim = total / FPS
    filtros.append("".join(f"[v{k}]" for k in range(len(segmentos)))
                   + f"concat=n={len(segmentos)}:v=1:a=0,"
                   + f"fade=t=in:st=0:d=0.4,fade=t=out:st={fim - 1.0:.3f}:d=1.0[v]")
    a = len(segmentos)
    filtros.append(f"[{a}:a]afade=t=out:st={fim - 1.0:.3f}:d=1.0[a]")
    rodar(["ffmpeg", "-y", "-v", "error", *entradas, "-i", str(trilha),
           "-filter_complex", ";".join(filtros), "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "28", "-tune", "stillimage",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2),
           "-c:a", "aac", "-b:a", "128k", "-ar", str(TAXA_AUDIO),
           "-movflags", "+faststart", "-t", f"{fim:.3f}", str(destino_mp4)])
    return cues


def escrever_vtt(video, cues, destino):
    partes = ["WEBVTT", ""]
    for i, (fala, (ini, fim)) in enumerate(zip(video["lines"], cues), 1):
        partes += [str(i), f"{tempo_vtt(ini)} --> {tempo_vtt(fim)}",
                   f"<v {fala['speaker']}>{fala['es']}", ""]
    destino.write_text("\n".join(partes), encoding="utf-8")


def conferir_vtt(video, arquivo):
    """Regras 2 e 3: uma legenda por fala, na ordem, com o texto exato."""
    blocos = arquivo.read_text(encoding="utf-8").strip().split("\n\n")[1:]
    textos = [re.sub(r"^<v [^>]*>", "", b.split("\n")[2]) for b in blocos]
    esperado = [f["es"] for f in video["lines"]]
    assert len(textos) == len(esperado), f"{len(textos)} legendas para {len(esperado)} falas"
    for i, (a, b) in enumerate(zip(textos, esperado), 1):
        assert a == b, f"Legenda {i} difere da fala:\n  {a}\n  {b}"


# ---------------------------------------------------------------------------


def gerar(video, so_quadros=False):
    vid = video["id"]
    print(f"== {vid} · {video['titleCard']}")
    pasta = BUILD / vid
    pasta.mkdir(parents=True, exist_ok=True)

    imagens, titulo = gerar_quadros(video, pasta)
    titulo.save(PASTA / f"{vid}.jpg", quality=90)
    if so_quadros:
        print(f"  quadros em {pasta}")
        return

    audios = gerar_audio(video, pasta)
    mp4 = PASTA / f"{vid}.mp4"
    cues = montar(video, audios, imagens, pasta, mp4)
    vtt = PASTA / f"{vid}.vtt"
    escrever_vtt(video, cues, vtt)
    conferir_vtt(video, vtt)
    dur = duracao(mp4)
    mb = mp4.stat().st_size / 1e6
    print(f"  ok: {mp4.name} ({dur:.1f} s, {mb:.1f} MB), {len(cues)} legendas, capa {vid}.jpg")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*", help="ids dos vídeos (padrão: todos)")
    ap.add_argument("--so-quadros", action="store_true", help="só desenha os quadros (sem áudio/vídeo)")
    args = ap.parse_args()

    dados = ler_roteiros()
    videos = {v["id"]: v for v in dados["videos"]}
    ids = args.ids or list(videos)
    for vid in ids:
        if vid not in videos:
            sys.exit(f"Vídeo desconhecido: {vid}. Opções: {', '.join(videos)}")
        gerar(videos[vid], args.so_quadros)


if __name__ == "__main__":
    main()
