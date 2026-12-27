# TWiLight DSi Updater

Atualize o [TWiLight Menu++](https://github.com/DS-Homebrew/TWiLightMenu) direto no Nintendo DSi, pelo Wi-Fi, sem PC.

*[English below](#english)*

## Como funciona

1. A cada 6 horas, este repositório verifica se saiu uma versão nova do TWiLight Menu++.
2. Se saiu, ele converte o pacote oficial do DSi de 7z para ZIP, sem alterar os arquivos, e atualiza a lista [`db.txt`](db.txt).
3. No DSi, uma versão modificada do [Kekatsu](https://github.com/cavv-dev/Kekatsu-DS) lê a lista, baixa e instala.

## Instalação

1. Baixe o `Kekatsu.nds` da [release "kekatsu"](../../releases/tag/kekatsu) e coloque na raiz do SD.
2. Crie o arquivo `Kekatsu/databases.txt` no SD com esta linha:

   ```
   TWiLight=https://raw.githubusercontent.com/FensBK/twilight-dsi-updater/main/db.txt
   ```

## Atualizar

1. Deixe o DSi no carregador e abra o Kekatsu.
2. Em **Databases**, escolha **TWiLight**.
3. **Browse all** → **TWiLight Menu++ (DSi)** → **Download** → **Yes**.
4. Se você usa os add-ons **Virtual Console** ou **Multimedia**, atualize-os também pela mesma lista. O TWiLight desativa add-ons de versões antigas.

São necessários uns 90 MB livres no SD.

## Mod: música do DSi ao vivo

O item **Mod: Live DSi Music** troca o `dsimenu.srldr` e o `settings.srldr` por versões que tocam a música do menu do DSi sorteando as notas na hora, como no console original.

- Só aparece na lista quando existe para a versão atual do TWiLight. Instale depois do **TWiLight Menu++ (DSi)**, e de novo a cada atualização.
- **Não inclui sons.** Sem estes arquivos no SD, extraídos do seu próprio DSi, o menu toca as músicas normais do TWiLight:
  - `_nds/TWiLightMenu/addons/DSi Menu Music.sdat`
  - `_nds/TWiLightMenu/addons/DSi Settings Music.sdat`
- Para remover, instale de novo o **TWiLight Menu++ (DSi)** pela lista.

O código-fonte (GPL-3.0) está no [fork do TWiLight](https://github.com/FensBK/TWiLightMenu/tree/musica-dsi-ao-vivo).

## Segurança da instalação

- Se o Wi-Fi cair, o download continua de onde parou, até depois de fechar o app.
- Todos os arquivos são extraídos em uma pasta temporária e conferidos antes de qualquer troca.
- Os arquivos substituídos vão para `/Kekatsu/backup`. Para voltar à versão anterior, copie o conteúdo dessa pasta para a raiz do SD. Só fica guardado o backup da última instalação.
- Se o DSi desligar durante a troca, abra o Kekatsu de novo e ele termina a instalação. Se nem o menu abrir, copie o backup pelo PC.
- A pasta `title` só é instalada em quem usa hiyaCFW.

**Limitação:** o Kekatsu original não valida certificados HTTPS, e esta versão mantém isso. Evite atualizar em redes Wi-Fi públicas.

## Mudanças no Kekatsu

O patch está em [`kekatsu/`](kekatsu) e se aplica ao commit `eb6bd7a` do Kekatsu. Compilado com BlocksDS 1.25.0.

- Biblioteca de Wi-Fi atualizada, que corrige o erro `len <= p->tot_len`.
- Instalação na raiz do SD para itens com a plataforma `sdroot`.
- Downloads funcionam mesmo sem a pasta `roms`.
- Corrigido o erro "Data abort" ao passar do último item em listas com menos de 5 itens.
- O app procura as próprias atualizações neste repositório.

## Créditos

- [TWiLight Menu++](https://github.com/DS-Homebrew/TWiLightMenu) (GPL-3.0): RocketRobz e colaboradores.
- [Kekatsu](https://github.com/cavv-dev/Kekatsu-DS) (MIT): Cavv.

Projeto não oficial, sem vínculo com eles nem com a Nintendo.

## English

Update TWiLight Menu++ directly on a Nintendo DSi over Wi-Fi. Every 6 hours this repository checks for a new release, repackages the official DSi files as ZIP, and updates [`db.txt`](db.txt). A modified Kekatsu downloads and installs them.

1. Copy `Kekatsu.nds` from the [release](../../releases/tag/kekatsu) to the root of the SD card.
2. Add this line to `Kekatsu/databases.txt`:
   `TWiLight=https://raw.githubusercontent.com/FensBK/twilight-dsi-updater/main/db.txt`
3. Open Kekatsu, load that database and download TWiLight Menu++ (DSi).
4. If you use the Virtual Console or Multimedia add-ons, update them from the same list.

**Mod: Live DSi Music** replaces two TWiLight programs with [modified ones](https://github.com/FensBK/TWiLightMenu/tree/musica-dsi-ao-vivo) that synthesize the randomized DSi Menu music live. It contains no sounds: they have to come from your own DSi. Install it again after each TWiLight update; it's only listed when it matches the current version.

Replaced files are kept in `/Kekatsu/backup`. HTTPS certificates aren't validated (same as the original Kekatsu), so avoid public Wi-Fi networks.
