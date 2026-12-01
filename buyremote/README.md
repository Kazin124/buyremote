# Buy Remote (Buy Point)

Fork do [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.3 com a identidade Buy Remote.
Licença: **AGPL-3.0**, a mesma do projeto original. Este repositório é o código-fonte
correspondente aos executáveis Buy Remote distribuídos pela Buy Point.

## Como funciona

Todo o rebranding fica em `buyremote/apply_brand.py`. O script roda no GitHub Actions antes
da compilação e:

| O que muda | Onde |
|---|---|
| Servidor de ID e chave pública embutidos | `libs/hbb_common/src/config.rs` |
| Nome interno `BuyRemote` (pastas, serviço) | `libs/hbb_common/src/config.rs` |
| Cores (azul `#0057D9`) | `flutter/lib/common.dart` |
| Ícones e logotipos | `res/*.ico`, `res/*.png`, `flutter/assets/` |
| Propriedades do `.exe` | `flutter/windows/runner/Runner.rc` |

## Logotipo oficial

Para usar o logotipo oficial, salve estes arquivos e faça commit:

- `buyremote/icon.png`: ícone quadrado, mínimo de 512×512, fundo transparente
- `buyremote/logo.png`: logotipo horizontal, proporção 5:1 (ex.: 600×120)

Sem esses arquivos, o script gera um ícone provisório com as letras "BR".

## Compilar

Em **Actions**, abra **Buy Remote - Windows** e clique em **Run workflow**. A compilação
precisa das variáveis do repositório `BR_SERVER` e `BR_KEY`.
