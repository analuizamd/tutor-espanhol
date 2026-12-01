"""Arte flat dos vídeos: personagens, cenários e cartões (tudo desenhado com Pillow).

Estilo (ROTEIROS.md, seção 2): ilustração flat, cores quentes (terracota, areia,
azul-marinho, verde-oliva e dourado), amigável e adulto.

Tudo é desenhado em "unidades" e multiplicado por um fator de escala, para sair
com borda suave (desenha grande e reduz com LANCZOS).
"""

import math

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1280, 720
SS = 2  # supersampling dos fundos e cartões

# Paleta
TERRACOTA = "#C8664A"
TERRACOTA_ESC = "#9C4A35"
AREIA = "#E9D3AE"
AREIA_CLARA = "#F4E6CC"
CREME = "#FFF8EC"
MARINHO = "#1F3550"
MARINHO_CLARO = "#2E4A6B"
OLIVA = "#6B7A3A"
OLIVA_ESC = "#525E2C"
DOURADO = "#D9A441"
TINTA = "#2B1E1A"

FONTE_AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
_FACES = {"bold": 0, "demi": 2, "medium": 5, "regular": 7, "heavy": 8}


def fonte(tamanho, peso="demi"):
    return ImageFont.truetype(FONTE_AVENIR, tamanho, index=_FACES[peso])


def rgb(cor):
    cor = cor.lstrip("#")
    return tuple(int(cor[i : i + 2], 16) for i in (0, 2, 4))


def com_alpha(cor, a):
    return rgb(cor) + (a,)


# ---------------------------------------------------------------------------
# Tela em unidades
# ---------------------------------------------------------------------------


class Tela:
    """Canvas RGBA onde as coordenadas são dadas em unidades (u px por unidade)."""

    def __init__(self, w, h, u, fundo=(0, 0, 0, 0), ox=0, oy=0):
        self.u, self.ox, self.oy = u, ox, oy
        tam = (round(w * u), round(h * u))
        if len(fundo) == 4 and fundo[3] == 255:
            # fundo opaco: RGB com desenho em modo RGBA, para cores translúcidas se misturarem
            self.img = Image.new("RGB", tam, fundo[:3])
            self.d = ImageDraw.Draw(self.img, "RGBA")
        else:
            self.img = Image.new("RGBA", tam, fundo)
            self.d = ImageDraw.Draw(self.img)

    def p(self, x, y):
        return ((x + self.ox) * self.u, (y + self.oy) * self.u)

    def pts(self, pts):
        return [self.p(x, y) for x, y in pts]

    def caixa(self, x0, y0, x1, y1):
        (a, b), (c, d) = self.p(x0, y0), self.p(x1, y1)
        return [a, b, c, d]

    def elipse(self, cx, cy, rx, ry, fill=None, outline=None, width=0):
        self.d.ellipse(self.caixa(cx - rx, cy - ry, cx + rx, cy + ry), fill=fill,
                       outline=outline, width=round(width * self.u))

    def circ(self, cx, cy, r, **kw):
        self.elipse(cx, cy, r, r, **kw)

    def ret(self, x0, y0, x1, y1, fill, r=0):
        if r:
            self.d.rounded_rectangle(self.caixa(x0, y0, x1, y1), radius=r * self.u, fill=fill)
        else:
            self.d.rectangle(self.caixa(x0, y0, x1, y1), fill=fill)

    def poli(self, pts, fill):
        self.d.polygon(self.pts(pts), fill=fill)

    def linha(self, pts, fill, width):
        self.d.line(self.pts(pts), fill=fill, width=round(width * self.u), joint="curve")

    def capsula(self, a, b, w, fill):
        self.linha([a, b], fill, w)
        self.circ(*a, w / 2, fill=fill)
        self.circ(*b, w / 2, fill=fill)

    def arco(self, cx, cy, rx, ry, ini, fim, fill, width):
        self.d.arc(self.caixa(cx - rx, cy - ry, cx + rx, cy + ry), ini, fim, fill=fill,
                   width=round(width * self.u))

    def fatia(self, cx, cy, rx, ry, ini, fim, fill):
        self.d.pieslice(self.caixa(cx - rx, cy - ry, cx + rx, cy + ry), ini, fim, fill=fill)


def pontos_elipse(cx, cy, rx, ry, ini, fim, n=24):
    return [
        (cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
        for a in [ini + (fim - ini) * i / (n - 1) for i in range(n)]
    ]


# ---------------------------------------------------------------------------
# Personagens
# ---------------------------------------------------------------------------
#
# Corpo inteiro em 300 x 700 unidades, de frente, centro em x=150.
# "E" = braço do lado esquerdo da tela; "D" = do lado direito.

UNID_PERS = 3  # px por unidade ao desenhar (reduzido depois)
MARGEM = 70  # espaço lateral para braços esticados
ALT_PERS = 700
LARG_PERS = 300 + 2 * MARGEM
TOPO_CABECA = 40  # y (em unidades) do alto do cabelo, para posicionar etiquetas

OMBRO = {"E": (92, 218), "D": (208, 218)}

# pose -> (cotovelo, mão) para o braço que faz o gesto, escrito para o lado "D".
# O outro braço fica parado. Espelhado em x para o lado "E".
GESTOS = {
    "parado": ((230, 320), (232, 420)),
    "acena": ((268, 250), (262, 135)),
    "aponta_si": ((230, 330), (172, 290)),
    "joinha": ((262, 330), (240, 250)),
    "estende": ((262, 300), (330, 300)),
    "apresenta": ((268, 300), (330, 230)),
    "copo": ((240, 335), (212, 292)),
    "aponta_longe": ((272, 215), (322, 160)),
    "dedos": ((262, 300), (250, 212)),
    "pouquinho": ((252, 330), (226, 268)),
    "celular": ((240, 335), (205, 292)),
}


def _espelha(pt):
    return (300 - pt[0], pt[1])


class Visual:
    def __init__(self, pele, cabelo, roupa, manga_cor, manga="longa", calca=MARINHO,
                 sapato="#3A2A20", labios="#8A3B2E"):
        self.pele, self.cabelo, self.roupa = pele, cabelo, roupa
        self.manga_cor, self.manga = manga_cor, manga
        self.calca, self.sapato, self.labios = calca, sapato, labios


def _sombra_pele(cor, f=0.85):
    r, g, b = rgb(cor)
    return (int(r * f), int(g * f), int(b * f))


def _braco(t, v, lado, cotovelo, mao, gesto):
    ombro = OMBRO[lado]
    t.capsula(ombro, cotovelo, 36, v.manga_cor)
    if v.manga == "longa":
        t.capsula(cotovelo, mao, 31, v.manga_cor)
    else:
        t.capsula(cotovelo, mao, 26, v.pele)
        t.capsula(ombro, cotovelo, 37, v.manga_cor)
    if gesto in ("acena", "apresenta"):
        # mão aberta: palma + dedos
        t.elipse(*mao, 17, 19, fill=v.pele)
        mx, my = mao
        for dx in (-11, -4, 3, 10):
            t.capsula((mx + dx, my - 8), (mx + dx * 1.3, my - 30), 7, v.pele)
        t.capsula((mx - 14, my + 2), (mx - 25, my - 10), 7, v.pele)
    elif gesto == "joinha":
        t.circ(*mao, 17, fill=v.pele)
        t.capsula((mao[0], mao[1] - 8), (mao[0], mao[1] - 33), 9, v.pele)
    elif gesto == "aponta_longe":
        # indicador continua a direção do antebraço
        dx, dy = mao[0] - cotovelo[0], mao[1] - cotovelo[1]
        k = 34 / math.hypot(dx, dy)
        t.circ(*mao, 16, fill=v.pele)
        t.capsula(mao, (mao[0] + dx * k, mao[1] + dy * k), 8, v.pele)
    elif gesto == "dedos":
        # dois dedos levantados (o «dos» de veintidós)
        mx, my = mao
        t.elipse(mx, my, 16, 17, fill=v.pele)
        t.capsula((mx - 5, my - 8), (mx - 9, my - 36), 8, v.pele)
        t.capsula((mx + 5, my - 8), (mx + 9, my - 36), 8, v.pele)
    elif gesto == "pouquinho":
        # polegar e indicador quase encostando
        mx, my = mao
        t.circ(mx, my, 15, fill=v.pele)
        t.capsula((mx - 4, my - 10), (mx - 6, my - 30), 7, v.pele)
        t.capsula((mx + 8, my - 8), (mx + 4, my - 22), 7, v.pele)
    elif gesto == "copo":
        mx, my = mao
        t.poli([(mx - 14, my - 46), (mx + 14, my - 46), (mx + 11, my + 6), (mx - 11, my + 6)],
               com_alpha("#FFFFFF", 150))
        t.poli([(mx - 13, my - 30), (mx + 13, my - 30), (mx + 11, my + 4), (mx - 11, my + 4)],
               "#F2A33A")
        t.circ(*mao, 15, fill=v.pele)
    elif gesto == "celular":
        mx, my = mao
        t.ret(mx - 15, my - 44, mx + 15, my + 8, MARINHO, r=5)
        t.ret(mx - 11, my - 39, mx + 11, my + 1, "#8EC5E8", r=3)
        t.circ(mx, my + 2, 14, fill=v.pele)
    else:
        t.circ(*mao, 16, fill=v.pele)


def _corpo(t, v, pose, lado_gesto, tronco_extra=None):
    """Pernas, tronco e braços. Devolve depois de desenhar o pescoço."""
    # pernas e sapatos
    t.ret(102, 420, 198, 470, v.calca, r=10)
    t.ret(103, 440, 147, 645, v.calca, r=8)
    t.ret(153, 440, 197, 645, v.calca, r=8)
    t.elipse(122, 650, 30, 14, fill=v.sapato)
    t.elipse(178, 650, 30, 14, fill=v.sapato)

    # braços parados (atrás do gesto)
    gesto = pose if pose in GESTOS else "parado"
    for lado in ("E", "D"):
        if lado == lado_gesto and gesto != "parado":
            continue
        cot, mao = GESTOS["parado"]
        if lado == "E":
            cot, mao = _espelha(cot), _espelha(mao)
        _braco(t, v, lado, cot, mao, "parado")

    # pescoço e tronco
    t.ret(134, 160, 166, 215, _sombra_pele(v.pele))
    tronco = [(96, 206), (204, 206), (212, 230), (204, 440), (96, 440), (88, 230)]
    if tronco_extra:
        tronco_extra(t, tronco)
    else:
        t.poli(tronco, v.roupa)
        t.circ(96, 228, 22, fill=v.roupa)
        t.circ(204, 228, 22, fill=v.roupa)

    # braço do gesto (na frente do tronco)
    if gesto != "parado":
        cot, mao = GESTOS[gesto]
        if lado_gesto == "E":
            cot, mao = _espelha(cot), _espelha(mao)
        _braco(t, v, lado_gesto, cot, mao, gesto)


def _cabeca(t, v):
    t.elipse(100, 126, 9, 14, fill=_sombra_pele(v.pele, 0.92))
    t.elipse(200, 126, 9, 14, fill=_sombra_pele(v.pele, 0.92))
    t.elipse(150, 120, 50, 60, fill=v.pele)


def _rosto(t, v, sobrancelha=None):
    sob = sobrancelha or v.cabelo
    for x in (130, 170):
        t.elipse(x, 128, 5.5, 6.5, fill=TINTA)
        t.circ(x + 1.8, 125.5, 1.6, fill="white")
    t.linha([(120, 112), (139, 110)], sob, 4)
    t.linha([(161, 110), (180, 112)], sob, 4)
    t.linha([(150, 132), (146, 146), (152, 148)], _sombra_pele(v.pele, 0.78), 2.5)
    t.arco(150, 152, 15, 10, 20, 160, v.labios, 3.5)
    blush = Image.new("RGBA", t.img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush)
    for x in (118, 182):
        (a, b), (c, d) = t.p(x - 11, 145), t.p(x + 11, 157)
        bd.ellipse([a, b, c, d], fill=com_alpha("#E0705A", 70))
    t.img.alpha_composite(blush)


def _carmen(t, pose, lado):
    v = Visual(pele="#E5B48F", cabelo="#6B4226", roupa=DOURADO, manga_cor=DOURADO,
               calca=MARINHO, labios="#A24A3A")
    t.circ(150, 50, 27, fill=v.cabelo)  # coque
    t.elipse(150, 108, 55, 52, fill=v.cabelo)  # cabelo atrás

    def blazer(t, tronco):
        t.poli(tronco, DOURADO)
        t.circ(96, 228, 22, fill=DOURADO)
        t.circ(204, 228, 22, fill=DOURADO)
        t.poli([(128, 206), (172, 206), (150, 275)], CREME)
        t.linha([(126, 206), (150, 300)], "#B9852C", 5)
        t.linha([(174, 206), (150, 300)], "#B9852C", 5)
        t.circ(150, 330, 5, fill="#8F6420")
        t.circ(150, 370, 5, fill="#8F6420")

    _corpo(t, v, pose, lado, blazer)
    _cabeca(t, v)
    # cabelo da frente, repartido de lado e preso
    t.fatia(150, 106, 52, 46, 180, 360, v.cabelo)
    t.poli([(98, 106), (140, 72), (120, 112)], v.cabelo)
    t.poli([(150, 64), (202, 104), (196, 120), (176, 96)], v.cabelo)
    _rosto(t, v, sobrancelha="#5A361F")
    # óculos redondos
    aro = "#3A2A20"
    for x in (130, 170):
        t.circ(x, 128, 14, outline=aro, width=3)
    t.linha([(144, 127), (156, 127)], aro, 3)
    t.linha([(116, 126), (104, 122)], aro, 3)
    t.linha([(184, 126), (196, 122)], aro, 3)


def _lucia(t, pose, lado):
    v = Visual(pele="#F0C6A4", cabelo="#1E1A1C", roupa="#F7F1E6", manga_cor="#F7F1E6",
               manga="curta", calca="#2B3E5C", sapato="#C8423B")
    t.ret(92, 70, 208, 178, v.cabelo, r=40)  # chanel (atrás)

    def listras(t, tronco):
        camada = Tela(LARG_PERS, ALT_PERS, t.u, ox=t.ox)
        camada.poli(tronco, "white")
        camada.circ(96, 228, 22, fill="white")
        camada.circ(204, 228, 22, fill="white")
        mascara = camada.img.split()[3]
        listrado = Tela(LARG_PERS, ALT_PERS, t.u, fundo=rgb("#F7F1E6") + (255,), ox=t.ox)
        for y in range(196, 450, 26):
            listrado.ret(60, y, 240, y + 12, "#C8423B")
        t.img.paste(listrado.img, (0, 0), mascara)

    v.manga_cor = "#C8423B"
    _corpo(t, v, pose, lado, listras)
    _cabeca(t, v)
    # franja reta
    t.fatia(150, 112, 54, 50, 180, 360, v.cabelo)
    t.ret(98, 80, 202, 104, v.cabelo, r=6)
    _rosto(t, v)
    # brincos de argola
    for x in (100, 200):
        t.circ(x, 152, 10, outline=DOURADO, width=3.5)


def _diego(t, pose, lado):
    v = Visual(pele="#C68B5E", cabelo="#2E211A", roupa=OLIVA, manga_cor=OLIVA,
               manga="curta", calca="#C9B48A", sapato="#5A3B28")
    # mochila (aparece dos lados e por cima dos ombros)
    t.ret(78, 196, 222, 400, TERRACOTA_ESC, r=26)
    for (cx, cy) in pontos_elipse(150, 82, 46, 36, 180, 360, 9):
        t.circ(cx, cy, 18, fill=v.cabelo)  # cachos de trás

    def camisa(t, tronco):
        t.poli(tronco, OLIVA)
        t.circ(96, 228, 22, fill=OLIVA)
        t.circ(204, 228, 22, fill=OLIVA)
        t.poli([(132, 206), (150, 232), (120, 228)], "#7E8E47")
        t.poli([(168, 206), (150, 232), (180, 228)], "#7E8E47")
        for y in (260, 300, 340, 380):
            t.circ(150, y, 3.5, fill=OLIVA_ESC)
        # alças da mochila
        t.capsula((114, 210), (110, 340), 14, "#5A2C20")
        t.capsula((186, 210), (190, 340), 14, "#5A2C20")

    _corpo(t, v, pose, lado, camisa)
    _cabeca(t, v)
    # barba curta: meia-lua no queixo + bigode
    barba = pontos_elipse(150, 120, 51, 61, 8, 172) + pontos_elipse(150, 140, 36, 30, 172, 8)
    t.poli(barba, "#3B2A20")
    t.elipse(150, 146, 17, 5, fill="#3B2A20")
    _rosto(t, v, sobrancelha="#2E211A")
    t.arco(150, 155, 13, 7, 20, 160, "#E9C3A6", 3)  # boca clara sobre a barba
    # cachos da frente
    for (cx, cy) in pontos_elipse(150, 98, 48, 40, 190, 350, 8):
        t.circ(cx, cy, 15, fill=v.cabelo)
    for (cx, cy) in pontos_elipse(150, 82, 30, 18, 200, 340, 5):
        t.circ(cx, cy, 14, fill=v.cabelo)


def _valentina(t, pose, lado):
    v = Visual(pele="#F3CDB0", cabelo="#B5502A", roupa="#F7F1E6", manga_cor="#4F6F96",
               calca="#2B2B33", sapato="#7A4A2C", labios="#B0503F")
    # cabelo ruivo longo (atrás)
    t.ret(88, 74, 212, 300, v.cabelo, r=48)

    def jaqueta(t, tronco):
        t.poli(tronco, "#4F6F96")
        t.circ(96, 228, 22, fill="#4F6F96")
        t.circ(204, 228, 22, fill="#4F6F96")
        t.poli([(130, 206), (170, 206), (162, 440), (138, 440)], CREME)  # camiseta
        t.linha([(128, 206), (140, 290)], "#3B5878", 5)  # gola
        t.linha([(172, 206), (160, 290)], "#3B5878", 5)
        for x in (112, 188):  # bolsos
            t.ret(x - 16, 290, x + 16, 316, "#3B5878", r=3)
            t.circ(x, 303, 3, fill=DOURADO)
        t.linha([(96, 400), (204, 400)], "#3B5878", 4)

    _corpo(t, v, pose, lado, jaqueta)
    _cabeca(t, v)
    # cabelo da frente, com risca de lado
    t.fatia(150, 110, 54, 50, 180, 360, v.cabelo)
    t.poli([(96, 110), (138, 66), (112, 150), (98, 170)], v.cabelo)
    t.poli([(150, 62), (204, 108), (204, 170), (184, 106)], v.cabelo)
    _rosto(t, v, sobrancelha="#8E3E22")
    for x, y in [(116, 140), (122, 146), (110, 147), (184, 140), (178, 146), (190, 147)]:
        t.circ(x, y, 1.8, fill="#C98466")  # sardas
    # cachecol celeste
    celeste, celeste_esc = "#8EC5E8", "#6FAAD2"
    t.ret(122, 178, 178, 214, celeste, r=16)
    t.capsula((160, 205), (168, 290), 20, celeste)
    t.capsula((172, 205), (186, 270), 18, celeste_esc)
    for y in (275, 283):
        t.linha([(158, y), (178, y)], CREME, 2)


PERSONAGENS = {
    "Profe Carmen": _carmen,
    "Lucía": _lucia,
    "Diego": _diego,
    "Valentina": _valentina,
}

_cache_pers = {}


def personagem(nome, pose="parado", lado="D"):
    """Imagem RGBA (LARG_PERS x ALT_PERS unidades * UNID_PERS) do personagem."""
    chave = (nome, pose, lado)
    if chave not in _cache_pers:
        if nome not in PERSONAGENS:
            raise NotImplementedError(f"Personagem ainda sem arte: {nome}")
        t = Tela(LARG_PERS, ALT_PERS, UNID_PERS, ox=MARGEM)
        PERSONAGENS[nome](t, pose, lado)
        _cache_pers[chave] = t.img
    return _cache_pers[chave]


def colocar(base, img_pers, cx, pe_y, altura, destaque=None):
    """Cola o personagem em `base` (1x) com o centro do corpo em cx e os pés em pe_y.

    destaque=True: contorno claro; False: apagado; None: normal.
    Devolve o y (px) do alto da cabeça.
    """
    escala = altura / ALT_PERS
    w = round(LARG_PERS * escala)
    h = round(ALT_PERS * escala)
    img = img_pers.resize((w, h), Image.LANCZOS)
    x0 = round(cx - w / 2)
    y0 = round(pe_y - 662 * escala)

    # sombra no chão
    sombra = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).ellipse(
        [cx - 95 * escala, pe_y - 14 * escala, cx + 95 * escala, pe_y + 14 * escala],
        fill=(40, 25, 15, 60))
    base.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(4)))

    if destaque is False:
        img = ImageEnhance.Color(img).enhance(0.6)
        img = ImageEnhance.Brightness(img).enhance(0.86)
    elif destaque is True:
        alpha = img.split()[3]
        borda = alpha.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1))
        contorno = Image.new("RGBA", img.size, rgb(CREME) + (0,))
        contorno.putalpha(borda)
        base.alpha_composite(contorno, (x0, y0))
    base.alpha_composite(img, (x0, y0))
    return y0 + TOPO_CABECA * escala


# ---------------------------------------------------------------------------
# Cenários (1280x720)
# ---------------------------------------------------------------------------


def _gradiente(t, y0, y1, c0, c1, x0=0, x1=W):
    c0, c1 = rgb(c0), rgb(c1)
    passos = int((y1 - y0) * t.u)
    for i in range(passos):
        f = i / max(1, passos - 1)
        cor = tuple(round(a + (b - a) * f) for a, b in zip(c0, c1))
        y = y0 * t.u + i
        t.d.line([(x0 * t.u, y), (x1 * t.u, y)], fill=cor)


def _oliveira_em_vaso(t, x, base_y, s=1.0):
    t.poli([(x - 45 * s, base_y - 90 * s), (x + 45 * s, base_y - 90 * s),
            (x + 34 * s, base_y), (x - 34 * s, base_y)], TERRACOTA)
    t.ret(x - 50 * s, base_y - 100 * s, x + 50 * s, base_y - 86 * s, TERRACOTA_ESC, r=4)
    t.capsula((x, base_y - 100 * s), (x - 6 * s, base_y - 190 * s), 12 * s, "#6E4B30")
    for dx, dy, r, c in [(-40, -230, 48, OLIVA), (35, -240, 52, OLIVA), (0, -280, 55, "#7E8E47"),
                         (-10, -210, 40, OLIVA_ESC), (45, -200, 36, "#7E8E47")]:
        t.circ(x + dx * s, base_y + dy * s, r * s, fill=c)


def _janela_arco(t, x, y, w, h, varanda=False):
    t.ret(x - 8, y - 8 + w / 2, x + w + 8, y + h + 8, CREME)
    t.fatia(x + w / 2, y + w / 2, w / 2 + 8, w / 2 + 8, 180, 360, CREME)
    t.ret(x, y + w / 2, x + w, y + h, MARINHO_CLARO)
    t.fatia(x + w / 2, y + w / 2, w / 2, w / 2, 180, 360, MARINHO_CLARO)
    t.linha([(x + w / 2, y), (x + w / 2, y + h)], CREME, 3)
    t.linha([(x, y + h * 0.55), (x + w, y + h * 0.55)], CREME, 3)
    if varanda:
        t.ret(x - 18, y + h, x + w + 18, y + h + 8, MARINHO)
        for i in range(9):
            xx = x - 14 + i * (w + 28) / 8
            t.linha([(xx, y + h + 8), (xx, y + h + 40)], MARINHO, 3)
        t.ret(x - 18, y + h + 38, x + w + 18, y + h + 44, MARINHO)


def cenario_patio():
    """Pátio de uma escola de idiomas em Madri, manhã ensolarada."""
    t = Tela(W, H, SS, fundo=rgb(AREIA) + (255,))
    _gradiente(t, 0, 200, "#9FCFDC", "#F2E2C4")
    t.circ(1150, 70, 80, fill=com_alpha("#FFE7A8", 110))
    t.circ(1150, 70, 48, fill=DOURADO)
    # fachada
    t.ret(0, 110, W, 530, "#E8C99A")
    t.ret(0, 110, W, 138, TERRACOTA)
    t.ret(0, 138, W, 146, TERRACOTA_ESC)
    for x in (60, 250, 930, 1120):
        _janela_arco(t, x, 180, 100, 120, varanda=True)
        _janela_arco(t, x, 380, 100, 110)
    # portão central em arco
    t.fatia(640, 300, 130, 130, 180, 360, TERRACOTA)
    t.ret(510, 300, 770, 530, TERRACOTA)
    t.fatia(640, 300, 108, 108, 180, 360, "#7A4A2C")
    t.ret(532, 300, 748, 530, "#7A4A2C")
    t.linha([(640, 192), (640, 530)], "#5E3820", 4)
    for x in (586, 694):
        t.circ(x, 420, 5, fill=DOURADO)
    # azulejos em volta do portão
    for x in (466, 782):
        t.ret(x, 316, x + 32, 530, MARINHO_CLARO)
        for i in range(6):
            cy = 334 + i * 35
            t.poli([(x + 16, cy - 12), (x + 28, cy), (x + 16, cy + 12), (x + 4, cy)], "#F1E3C8")
            t.circ(x + 16, cy, 4, fill=DOURADO)
    # chão de pedra
    t.ret(0, 530, W, H, "#D8B686")
    t.ret(0, 530, W, 540, "#C29E6E")
    for y in (585, 650):
        t.linha([(0, y), (W, y)], "#C9A574", 2)
    for i in range(-6, 20):
        x = 640 + (i - 7) * 110
        t.linha([(640 + (x - 640) * 0.45, 540), (x, H)], "#C9A574", 2)
    _oliveira_em_vaso(t, 95, 640)
    _oliveira_em_vaso(t, 1190, 640)
    return t.img.resize((W, H), Image.LANCZOS)


def cenario_carmen():
    """Quadro próprio da Profe Carmen: parede clara, faixa terracota e um disco dourado."""
    t = Tela(W, H, SS, fundo=rgb(AREIA_CLARA) + (255,))
    t.ret(0, 500, W, H, TERRACOTA)
    t.ret(0, 492, W, 500, TERRACOTA_ESC)
    # quadro abstrato na parede
    t.ret(930, 120, 1170, 300, MARINHO)
    t.circ(1010, 220, 50, fill=DOURADO)
    t.poli([(960, 300), (1080, 170), (1170, 300)], OLIVA)
    # estante com livros
    t.ret(80, 170, 330, 182, "#7A4A2C")
    x = 100
    for w, h, c in [(26, 80, MARINHO), (22, 70, TERRACOTA), (30, 86, OLIVA),
                    (20, 64, DOURADO), (28, 78, MARINHO_CLARO)]:
        t.ret(x, 170 - h, x + w, 170, c, r=3)
        x += w + 6
    _oliveira_em_vaso(t, 1150, 560, s=0.7)
    return t.img.resize((W, H), Image.LANCZOS)


def cenario_terraco():
    """Terraço em Montevidéu no fim de tarde, com a cidade ao fundo e luzinhas penduradas."""
    t = Tela(W, H, SS, fundo=rgb(MARINHO) + (255,))
    _gradiente(t, 0, 200, "#2E4A6B", "#C8664A")
    _gradiente(t, 200, 400, "#C8664A", "#F0B865")
    t.circ(980, 380, 60, fill=com_alpha("#FFE7A8", 120))
    t.circ(980, 380, 40, fill="#F7C873")
    # rio ao fundo
    t.ret(0, 372, W, 430, "#5D6F8A")
    for x in range(-40, W, 120):
        t.linha([(x, 395), (x + 50, 395)], com_alpha("#F0B865", 160), 2)
    # silhueta da cidade (com uma torre alta)
    silhueta = "#3A3550"
    for x, w, h in [(0, 90, 70), (80, 70, 110), (150, 110, 60), (250, 60, 130), (300, 120, 90),
                    (420, 80, 150), (490, 100, 70), (600, 70, 100), (660, 120, 80), (780, 60, 120),
                    (830, 100, 75), (920, 90, 105), (1000, 110, 65), (1100, 80, 115), (1170, 120, 85)]:
        t.ret(x, 400 - h, x + w, 432, silhueta)
    t.ret(520, 200, 580, 432, silhueta)  # torre
    t.ret(532, 160, 568, 205, silhueta)
    t.fatia(550, 160, 18, 26, 180, 360, silhueta)
    t.linha([(550, 134), (550, 100)], silhueta, 3)
    for x, y in [(96, 352), (270, 300), (300, 330), (440, 280), (460, 300), (540, 240),
                 (556, 270), (690, 340), (800, 310), (940, 330), (1120, 320), (1200, 345)]:
        t.ret(x, y, x + 8, y + 10, com_alpha("#F7C873", 210))
    # piso de lajotas e mureta
    t.ret(0, 470, W, H, "#B85E44")
    for y in (520, 590, 670):
        t.linha([(0, y), (W, y)], "#A4523B", 2)
    for i in range(-8, 22):
        x = 640 + (i - 7) * 100
        t.linha([(640 + (x - 640) * 0.5, 470), (x, H)], "#A4523B", 2)
    t.ret(0, 432, W, 478, AREIA)
    t.ret(0, 426, W, 438, CREME)
    for x in range(20, W, 60):
        t.ret(x, 438, x + 22, 470, "#E2C597", r=8)
    # luzinhas penduradas
    for x0, x1, y0, flecha in [(-20, 660, 40, 90), (620, 1300, 30, 100)]:
        pts = [(x0 + (x1 - x0) * i / 30, y0 + flecha * 4 * (i / 30) * (1 - i / 30))
               for i in range(31)]
        t.linha(pts, "#2A2230", 2)
        for x, y in pts[1:-1:2]:
            t.circ(x, y + 9, 13, fill=com_alpha("#FFE7A8", 70))
            t.circ(x, y + 9, 6, fill="#FFD77A")
    # vasos nas pontas
    _oliveira_em_vaso(t, 95, 660, s=0.9)
    _oliveira_em_vaso(t, 1190, 660, s=0.9)
    return t.img.resize((W, H), Image.LANCZOS)


def cenario_cafe():
    """Café aconchegante em Madri: azulejos, prateleira de xícaras, luminárias e janela para a rua."""
    t = Tela(W, H, SS, fundo=rgb("#EFD9B4") + (255,))
    # janela com a rua (prédios de Madri e varandas)
    t.ret(470, 90, 810, 400, "#7A4A2C", r=6)
    t.ret(486, 106, 794, 384, "#BFE0E8")
    t.ret(486, 250, 794, 384, "#E8C99A")
    for x in (500, 600, 700):
        t.ret(x, 200, x + 70, 384, "#D9A97A")
        t.ret(x + 18, 230, x + 52, 290, MARINHO_CLARO)
        t.ret(x + 10, 290, x + 60, 296, MARINHO)
    t.linha([(640, 106), (640, 384)], "#7A4A2C", 8)
    t.linha([(486, 245), (794, 245)], "#7A4A2C", 8)
    # prateleiras com xícaras e potes
    for x0, x1 in ((40, 400), (880, 1240)):
        for y in (170, 290):
            t.ret(x0, y, x1, y + 12, "#7A4A2C")
            for i, x in enumerate(range(x0 + 20, x1 - 40, 62)):
                if i % 3 == 2:
                    t.ret(x, y - 64, x + 34, y, [OLIVA, DOURADO, TERRACOTA][(x // 62) % 3], r=6)
                else:
                    t.ret(x, y - 36, x + 36, y, CREME, r=5)
                    t.arco(x + 40, y - 20, 9, 10, 270, 90, CREME, 4)
    # azulejos na metade de baixo da parede
    t.ret(0, 420, W, H, MARINHO_CLARO)
    for y in range(424, H, 46):
        for x in range(4, W, 46):
            t.ret(x, y, x + 42, y + 42, "#F1E3C8", r=3)
            t.poli([(x + 21, y + 7), (x + 35, y + 21), (x + 21, y + 35), (x + 7, y + 21)], MARINHO_CLARO)
            t.circ(x + 21, y + 21, 4, fill=DOURADO)
    t.ret(0, 412, W, 424, "#7A4A2C")
    # luminárias pendentes
    for x in (250, 1030):
        t.linha([(x, 0), (x, 70)], TINTA, 3)
        t.fatia(x, 100, 52, 40, 180, 360, DOURADO)
        t.circ(x, 102, 70, fill=com_alpha("#FFE7A8", 60))
        t.elipse(x, 102, 14, 8, fill="#FFF2C6")
    # encostos das cadeiras (as pessoas sentam na frente deles)
    for x in (400, 880):
        t.ret(x - 120, 360, x + 120, 620, "#8A5634", r=26)
        t.ret(x - 100, 380, x + 100, 600, "#A0663F", r=20)
    return t.img.resize((W, H), Image.LANCZOS)


def frente_mesa():
    """Mesa de madeira em primeiro plano, com duas xícaras: esconde as pernas de quem está sentado."""
    t = Tela(W, H, SS)
    t.ret(-20, 585, W + 20, 610, "#8A5634", r=8)
    t.ret(-20, 600, W + 20, H + 20, "#7A4A2C")
    t.linha([(0, 640), (W, 640)], "#6A3F24", 3)
    t.linha([(0, 690), (W, 690)], "#6A3F24", 3)
    for x in (470, 800):
        t.elipse(x, 586, 46, 10, fill=CREME)
        t.ret(x - 28, 540, x + 28, 584, CREME, r=8)
        t.elipse(x, 540, 28, 7, fill="#6B3E22")
        t.arco(x + 34, 560, 12, 14, 270, 90, CREME, 6)
    return t.img.resize((W, H), Image.LANCZOS)


# ---------------------------------------------------------------------------
# Fotos no celular (a1-03-familia)
# ---------------------------------------------------------------------------

RETRATOS = {
    # pele, cabelo, roupa, estilo do cabelo
    "pablo": ("#F0C6A4", "#1E1A1C", TERRACOTA, "curto"),
    "ana": ("#E8BA98", "#4A2E22", OLIVA, "ondulado"),
    "luis": ("#E0AE88", "#8C8C8C", MARINHO, "careca"),
}


def _retrato(nome, w, h):
    """Foto de família em estilo flat: busto sobre um fundo claro."""
    pele, cabelo, roupa, estilo = RETRATOS[nome]
    t = Tela(w, h, 3, fundo=rgb("#DCEBF0") + (255,))
    cx = w / 2
    t.circ(cx + 60, 40, 30, fill="#F3D58F")
    t.ret(0, h * 0.72, w, h, "#CFE0C4")
    if estilo == "ondulado":
        for dx, dy in ((-34, 0), (34, 0), (-30, 34), (30, 34)):
            t.circ(cx + dx, h * 0.4 + dy, 24, fill=cabelo)
    t.elipse(cx, h + 10, 70, 60, fill=roupa)
    t.ret(cx - 12, h * 0.55, cx + 12, h * 0.72, pele)
    t.elipse(cx, h * 0.42, 34, 40, fill=pele)
    if estilo == "curto":
        t.fatia(cx, h * 0.38, 36, 34, 180, 360, cabelo)
        t.ret(cx - 36, h * 0.30, cx + 30, h * 0.36, cabelo, r=4)
    elif estilo == "ondulado":
        t.fatia(cx, h * 0.38, 38, 34, 180, 360, cabelo)
    else:  # careca com laterais grisalhas, bigode e óculos
        t.elipse(cx - 32, h * 0.40, 6, 12, fill=cabelo)
        t.elipse(cx + 32, h * 0.40, 6, 12, fill=cabelo)
        t.elipse(cx, h * 0.48, 14, 4, fill=cabelo)
        for x in (cx - 13, cx + 13):
            t.circ(x, h * 0.42, 9, outline=TINTA, width=2)
    for x in (cx - 13, cx + 13):
        t.circ(x, h * 0.42, 3.5, fill=TINTA)
    t.arco(cx, h * 0.50, 10, 6, 20, 160, "#8A3B2E", 2.5)
    return t.img.resize((round(w), round(h)), Image.LANCZOS).convert("RGBA")


def celular_com_foto(base, nome, cx=640, cy=300):
    """Celular grande no centro da cena mostrando uma foto (o «plano do celular» do roteiro)."""
    w, h = 190, 340
    x0, y0 = cx - w / 2, cy - h / 2
    sombra = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([x0 + 8, y0 + 12, x0 + w + 8, y0 + h + 12], 30, fill=(30, 20, 10, 90))
    base.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 30, fill=MARINHO)
    d.rounded_rectangle([x0 + 76, y0 + 12, x0 + w - 76, y0 + 20], 4, fill="#0F1E30")
    foto = _retrato(nome, w - 24, h - 60)
    base.alpha_composite(foto, (round(x0 + 12), round(y0 + 32)))


CENARIOS = {
    "a1-01-saludos": cenario_patio,
    "a1-02-origen": cenario_terraco,
    "a1-03-familia": cenario_cafe,
}

# Primeiro plano (desenhado por cima dos personagens), quando o cenário tem.
FRENTES = {
    "a1-03-familia": frente_mesa,
}


# ---------------------------------------------------------------------------
# Texto e cartões
# ---------------------------------------------------------------------------


def quebrar(texto, f, largura):
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = f"{atual} {palavra}".strip()
        if f.getlength(teste) <= largura or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def etiqueta_nome(base, nome, cx, y, alinhar="centro"):
    """Pílula azul-marinho com o nome de quem fala."""
    f = fonte(28 * SS, "demi")
    larg = f.getlength(nome) + 70 * SS
    alt = 54 * SS
    camada = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    x0 = cx * SS - larg / 2 if alinhar == "centro" else cx * SS
    y0 = y * SS
    d.rounded_rectangle([x0 + 3 * SS, y0 + 4 * SS, x0 + larg + 3 * SS, y0 + alt + 4 * SS],
                        radius=alt / 2, fill=(20, 20, 30, 70))
    d.rounded_rectangle([x0, y0, x0 + larg, y0 + alt], radius=alt / 2, fill=MARINHO)
    d.ellipse([x0 + 20 * SS, y0 + alt / 2 - 7 * SS, x0 + 34 * SS, y0 + alt / 2 + 7 * SS],
              fill=DOURADO)
    d.text((x0 + 46 * SS, y0 + alt / 2), nome, font=f, fill=CREME, anchor="lm")
    base.alpha_composite(camada.resize((W, H), Image.LANCZOS))


def cartao_recuerda(base, itens, x0=540, y0=110, x1=1240, y1=590):
    camada = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    s = lambda *v: [c * SS for c in v]  # noqa: E731
    d.rounded_rectangle(s(x0 + 6, y0 + 10, x1 + 6, y1 + 10), radius=28 * SS, fill=(40, 25, 15, 60))
    d.rounded_rectangle(s(x0, y0, x1, y1), radius=28 * SS, fill=CREME)
    d.rounded_rectangle(s(x0, y0, x1, y0 + 96), radius=28 * SS, fill=TERRACOTA)
    d.rectangle(s(x0, y0 + 60, x1, y0 + 96), fill=TERRACOTA)
    d.text(((x0 + 40) * SS, (y0 + 50) * SS), "Recuerda", font=fonte(46 * SS, "bold"),
           fill=CREME, anchor="lm")

    f = fonte(30 * SS, "demi")
    larg = (x1 - x0 - 110) * SS
    blocos = [quebrar(item, f, larg) for item in itens]
    alt_linha = 42
    total = sum(len(b) for b in blocos) * alt_linha + (len(blocos) - 1) * 26
    y = y0 + 96 + ((y1 - y0 - 96) - total) / 2
    for b in blocos:
        d.ellipse(s(x0 + 40, y + 13, x0 + 56, y + 29), fill=DOURADO)
        for linha in b:
            d.text(((x0 + 76) * SS, (y + 21) * SS), linha, font=f, fill=MARINHO, anchor="lm")
            y += alt_linha
        y += 26
    base.alpha_composite(camada.resize((W, H), Image.LANCZOS))


def cartao_titulo(titulo_cartao, nome_app):
    codigo, _, titulo = titulo_cartao.partition(" · ")
    t = Tela(W, H, SS, fundo=rgb(MARINHO) + (255,))
    t.circ(1180, 700, 260, fill=TERRACOTA)
    t.circ(1180, 700, 170, fill=TERRACOTA_ESC)
    t.circ(80, 40, 150, fill=OLIVA)
    t.circ(80, 40, 90, fill=OLIVA_ESC)
    t.circ(1060, 150, 20, fill=DOURADO)
    img = t.img
    d = ImageDraw.Draw(img)
    f_cod = fonte(36 * SS, "bold")
    larg = f_cod.getlength(codigo) + 56 * SS
    cy = 250 * SS
    d.rounded_rectangle([W * SS / 2 - larg / 2, cy - 32 * SS, W * SS / 2 + larg / 2, cy + 32 * SS],
                        radius=32 * SS, fill=DOURADO)
    d.text((W * SS / 2, cy), codigo, font=f_cod, fill=MARINHO, anchor="mm")
    f_tit = fonte(76 * SS, "bold")
    linhas = quebrar(titulo, f_tit, 1000 * SS)
    y = 370 * SS
    for linha in linhas:
        d.text((W * SS / 2, y), linha, font=f_tit, fill=CREME, anchor="mm")
        y += 92 * SS
    d.line([(W * SS / 2 - 60 * SS, y + 6 * SS), (W * SS / 2 + 60 * SS, y + 6 * SS)],
           fill=DOURADO, width=5 * SS)
    d.text((W * SS / 2, 650 * SS), nome_app, font=fonte(28 * SS, "demi"), fill=AREIA,
           anchor="mm")
    return img.resize((W, H), Image.LANCZOS).convert("RGB")


def cartao_final(nome_app):
    t = Tela(W, H, SS, fundo=rgb(MARINHO) + (255,))
    img = t.img
    d = ImageDraw.Draw(img)
    d.text((W * SS / 2, 340 * SS), nome_app, font=fonte(90 * SS, "bold"), fill=CREME, anchor="mm")
    d.line([(W * SS / 2 - 80 * SS, 420 * SS), (W * SS / 2 + 80 * SS, 420 * SS)], fill=DOURADO,
           width=6 * SS)
    return img.resize((W, H), Image.LANCZOS).convert("RGB")
