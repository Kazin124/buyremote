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

# Paleta Buy Point (azul / branco / preto)
BLUE = (0, 87, 217)             # #0057D9
BLUE_DARK = (0, 58, 150)        # #003A96
WHITE = (255, 255, 255)
BLACK = (17, 17, 17)            # #111111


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
    hexblue = "%02X%02X%02X" % BLUE
    replace_once(common, r"static const Color accent = Color\(0xFF0071FF\);",
                 f"static const Color accent = Color(0xFF{hexblue});")
    replace_once(common, r"static const Color accent50 = Color\(0x770071FF\);",
                 f"static const Color accent50 = Color(0x77{hexblue});")
    replace_once(common, r"static const Color accent80 = Color\(0xAA0071FF\);",
                 f"static const Color accent80 = Color(0xAA{hexblue});")
    replace_once(common, r"static const Color button = Color\(0xFF2C8CFF\);",
                 f"static const Color button = Color(0xFF{hexblue});")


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
    """Icone: logo oficial (buyremote/icon.png) ou provisorio 'BR'."""
    custom = BRAND_DIR / "icon.png"
    if custom.exists():
        return Image.open(custom).convert("RGBA").resize((size, size), Image.LANCZOS)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=size // 5, fill=BLUE)
    d.rounded_rectangle([size * 0.08, size * 0.66, size * 0.92, size * 0.74],
                        radius=size // 40, fill=BLUE_DARK)
    f = _font(int(size * 0.42))
    d.text((size / 2, size * 0.42), "BR", font=f, fill=WHITE, anchor="mm")
    return img


def make_logo(text_color, size=(600, 120)) -> Image.Image:
    """Logo da tela inicial (max 300x60 exibido). Oficial: buyremote/logo.png."""
    custom = BRAND_DIR / "logo.png"
    if custom.exists():
        return Image.open(custom).convert("RGBA")
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    icon = make_icon_image(h).resize((h, h), Image.LANCZOS)
    img.paste(icon, (0, 0), icon)
    d.text((h + 24, h / 2), DISPLAY_NAME, font=_font(int(h * 0.5)), fill=text_color, anchor="lm")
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
    make_logo(BLACK).save(ROOT / "flutter/assets/logo_light.png")
    make_logo(WHITE).save(ROOT / "flutter/assets/logo_dark.png")
    print("[apply_brand] logos: flutter/assets/logo_light.png, logo_dark.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", required=True, help="host do hbbs (ID server)")
    ap.add_argument("--key", required=True, help="conteudo de id_ed25519.pub")
    a = ap.parse_args()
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
