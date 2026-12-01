#!/usr/bin/env python3
"""Aplica a identidade Buy Remote sobre o codigo do RustDesk.

Executado pelo GitHub Actions ANTES da compilacao. Nao altera o historico:
todo o rebranding fica concentrado aqui, o que facilita atualizar para
novas versoes do RustDesk (basta rodar o script de novo).

Uso:
  python buyremote/apply_brand.py --server <host> --key <chave_publica>

Requer: Python 3.8+ e Pillow (pip install pillow).
"""
import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BRAND_DIR = Path(__file__).resolve().parent

APP_NAME = "BuyRemote"          # nome interno (pastas, servico, pipes): sem espacos
DISPLAY_NAME = "Buy Remote"     # nome exibido nas propriedades do .exe
COMPANY = "Buy Point"

# Paleta Buy Point (vermelho / branco / preto)
RED = (215, 25, 32)             # #D71920
RED_DARK = (150, 12, 18)        # #960C12
WHITE = (255, 255, 255)
BLACK = (17, 17, 17)            # #111111
GRAY = (110, 110, 110)
LIGHT_GRAY = (170, 170, 170)


def replace_once(path: Path, pattern: str, repl: str, flags=0) -> None:
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(pattern, repl, text, count=1, flags=flags)
    if n != 1:
        sys.exit(f"[apply_brand] padrao nao encontrado em {path}: {pattern}")
    path.write_text(new, encoding="utf-8", newline="")
    print(f"[apply_brand] ok: {path.relative_to(ROOT)}")


def patch_core(server: str, key: str) -> None:
    cfg = ROOT / "libs/hbb_common/src/config.rs"
    replace_once(
        cfg,
        r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\];',
        f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{server}"];',
    )
    replace_once(
        cfg,
        r'pub const RS_PUB_KEY: &str = "[^"]*";',
        f'pub const RS_PUB_KEY: &str = "{key}";',
    )
    replace_once(
        cfg,
        r'pub static ref APP_NAME: RwLock<String> = RwLock::new\("RustDesk"\.to_owned\(\)\);',
        f'pub static ref APP_NAME: RwLock<String> = RwLock::new("{APP_NAME}".to_owned());',
    )


def patch_theme() -> None:
    common = ROOT / "flutter/lib/common.dart"
    hexred = "%02X%02X%02X" % RED
    replace_once(common, r"static const Color accent = Color\(0xFF0071FF\);",
                 f"static const Color accent = Color(0xFF{hexred});")
    replace_once(common, r"static const Color accent50 = Color\(0x770071FF\);",
                 f"static const Color accent50 = Color(0x77{hexred});")
    replace_once(common, r"static const Color accent80 = Color\(0xAA0071FF\);",
                 f"static const Color accent80 = Color(0xAA{hexred});")
    replace_once(common, r"static const Color button = Color\(0xFF2C8CFF\);",
                 f"static const Color button = Color(0xFF{hexred});")
    replace_once(common, r"static const Color idColor = Color\(0xFF00B6F0\);",
                 f"static const Color idColor = Color(0xFF{hexred});")


def patch_exe_metadata() -> None:
    rc = ROOT / "flutter/windows/runner/Runner.rc"
    replace_once(rc, r'VALUE "CompanyName", "[^"]*"', f'VALUE "CompanyName", "{COMPANY}"')
    replace_once(rc, r'VALUE "FileDescription", "[^"]*"',
                 f'VALUE "FileDescription", "{DISPLAY_NAME} - Suporte remoto {COMPANY}"')
    replace_once(rc, r'VALUE "ProductName", "[^"]*"', f'VALUE "ProductName", "{DISPLAY_NAME}"')
    replace_once(
        rc, r'VALUE "LegalCopyright", "[^"]*"',
        f'VALUE "LegalCopyright", "{COMPANY}. Baseado no RustDesk (AGPL-3.0), '
        'Copyright Purslane Tech Pte. Ltd."',
    )


def _font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_icon_image(size: int = 512) -> Image.Image:
    """Icone: oficial (buyremote/icon.png) ou provisorio (monitor + cursor).

    Desenhado em 4x e reduzido, para bordas suaves.
    """
    custom = BRAND_DIR / "icon.png"
    if custom.exists():
        return Image.open(custom).convert("RGBA").resize((size, size), Image.LANCZOS)
    S = 2048
    u = S / 100.0
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # fundo vermelho com leve faixa inferior mais escura
    d.rounded_rectangle([0, 0, S - 1, S - 1], radius=22 * u, fill=RED_DARK)
    d.rounded_rectangle([0, 0, S - 1, S - 6 * u], radius=22 * u, fill=RED)
    # monitor: moldura branca, tela preta
    d.rounded_rectangle([17 * u, 20 * u, 83 * u, 66 * u], radius=7 * u, fill=WHITE)
    d.rounded_rectangle([22 * u, 25 * u, 78 * u, 61 * u], radius=3.5 * u, fill=BLACK)
    # pe do monitor
    d.polygon([(44 * u, 66 * u), (56 * u, 66 * u), (59 * u, 76 * u), (41 * u, 76 * u)], fill=WHITE)
    d.rounded_rectangle([32 * u, 75 * u, 68 * u, 80 * u], radius=2.5 * u, fill=WHITE)
    # cursor (seta) branco com contorno vermelho, dentro da tela
    ox, oy, k = 41 * u, 30 * u, 1.05 * u
    arrow = [(0, 0), (0, 24), (6, 18.5), (10, 27), (14, 25.3), (10, 17), (18, 17)]
    pts = [(ox + x * k, oy + y * k) for x, y in arrow]
    d.polygon(pts, fill=WHITE, outline=RED, width=int(1.6 * u))
    # sinal de conexao (ondas) no canto da tela
    for i, r in enumerate((5, 9)):
        cx, cy = 70 * u, 53 * u
        d.arc([cx - r * u, cy - r * u, cx + r * u, cy + r * u], start=200, end=250,
              fill=RED, width=int(1.8 * u))
    d.ellipse([69 * u, 52 * u, 71.5 * u, 54.5 * u], fill=RED)
    return img.resize((size, size), Image.LANCZOS)


def make_logo(dark_bg: bool, size=(900, 180)) -> Image.Image:
    """Logo horizontal da tela inicial (exibido em ate 300x60).

    Oficial: buyremote/logo.png (claro) e buyremote/logo_dark.png (escuro).
    """
    custom = BRAND_DIR / ("logo_dark.png" if dark_bg else "logo.png")
    if not custom.exists():
        custom = BRAND_DIR / "logo.png"
    if custom.exists():
        return Image.open(custom).convert("RGBA")
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = int(h * 0.06)
    isz = h - 2 * pad
    icon = make_icon_image(isz)
    img.paste(icon, (pad, pad), icon)
    x = pad + isz + int(h * 0.16)
    big = _font(int(h * 0.42))
    small = _font(int(h * 0.15))
    word1_color = WHITE if dark_bg else BLACK
    y = h * 0.44
    d.text((x, y), "Buy", font=big, fill=word1_color, anchor="ls")
    x2 = x + d.textlength("Buy ", font=big)
    d.text((x2, y), "Remote", font=big, fill=RED, anchor="ls")
    d.text((x + 3, h * 0.72), "SUPORTE REMOTO  •  BUY POINT", font=small,
           fill=LIGHT_GRAY if dark_bg else GRAY, anchor="ls")
    return img


def write_icons() -> None:
    icon = make_icon_image(512)
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    for rel in ("res/icon.ico", "res/tray-icon.ico", "flutter/windows/runner/resources/app_icon.ico"):
        icon.save(ROOT / rel, format="ICO", sizes=ico_sizes)
        print(f"[apply_brand] icone: {rel}")
    for rel, px in (("res/icon.png", 256), ("res/32x32.png", 32), ("res/64x64.png", 64),
                    ("res/128x128.png", 128), ("res/128x128@2x.png", 256),
                    ("flutter/assets/icon.png", 256)):
        icon.resize((px, px), Image.LANCZOS).save(ROOT / rel)
        print(f"[apply_brand] icone: {rel}")
    make_logo(dark_bg=False).save(ROOT / "flutter/assets/logo_light.png")
    make_logo(dark_bg=True).save(ROOT / "flutter/assets/logo_dark.png")
    print("[apply_brand] logos: flutter/assets/logo_light.png, logo_dark.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", help="host do hbbs (ID server)")
    ap.add_argument("--key", help="conteudo de id_ed25519.pub")
    ap.add_argument("--preview", metavar="PASTA",
                    help="so gera icone e logos nesta pasta, sem alterar o codigo")
    a = ap.parse_args()
    if a.preview:
        out = Path(a.preview)
        out.mkdir(parents=True, exist_ok=True)
        make_icon_image(512).save(out / "icon.png")
        make_logo(dark_bg=False).save(out / "logo_light.png")
        make_logo(dark_bg=True).save(out / "logo_dark.png")
        print(f"[apply_brand] previa gerada em {out}")
        return
    if not a.server or not a.key:
        ap.error("--server e --key sao obrigatorios")
    if not re.fullmatch(r"[A-Za-z0-9.\-:\[\]]+", a.server):
        sys.exit("[apply_brand] --server invalido")
    if not re.fullmatch(r"[A-Za-z0-9+/]{43}=", a.key):
        sys.exit("[apply_brand] --key invalida (esperado base64 de 32 bytes)")
    patch_core(a.server, a.key)
    patch_theme()
    patch_exe_metadata()
    write_icons()
    print("[apply_brand] concluido")


if __name__ == "__main__":
    main()
