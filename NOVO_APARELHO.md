# Guia rápido: configurar um novo SmallTV-Ultra (para um novo chat)

> **Cole isto no início de um novo chat (Claude Code, Antigravity etc.):**
> *"Leia `NOVO_APARELHO.md` e `HANDOFF_CLAUDE.md` na raiz deste projeto. Vou configurar um novo SmallTV. O IP dele é `<IP>`. Siga o guia a partir do passo que corresponde ao estado do aparelho e me pergunte só o que for decisão minha."*

Este repositório é um fork de [`giovi321/smalltv-mod`](https://github.com/giovi321/smalltv-mod) com estas adições (branch `agy-mod`):

| O quê | Onde |
|---|---|
| Firmware `3.28.0-agy`: overlay de atividade do Claude Code / Antigravity e tela "tocando agora" do Spotify | `src/features/usage/` (`UsageClient`, `UsageMode`, `NowPlaying`), `src/main.cpp`, `src/WebPortal.cpp`, `src/config.h`, `platformio.ini` |
| Tema de relógio `pixel-room-plus` (menina pixelada, animais, janela por horário, chuva) | `examples/themes/make_pixel_room_plus.py` gera `examples/themes/pixel-room-plus/` |
| Bridge dos agentes (hooks) | `tools/smalltv_ai_bridge.py` |
| Bridge do Spotify + início automático | `tools/smalltv_spotify.py`, `tools/install_spotify_autostart.ps1` |
| Histórico detalhado da primeira configuração | `HANDOFF_CLAUDE.md` |

---

## 0. Regras que não podem ser quebradas

- **A USB-C do SmallTV-Ultra é só energia.** Tudo é por Wi-Fi (OTA). Um flash errado só se recupera soldando nos pads UART do ESP-12F.
- **Só envie binário de ESP8266.** Antes de qualquer OTA, confira: primeiro byte `0xE9` e entry point `0x4010xxxx`. Nunca `.bin.gz`, nunca imagem de ESP32/C2.
  ```powershell
  python -c "import struct;b=open('.pio/build/smalltv/firmware.bin','rb').read();print(len(b),hex(b[0]),hex(struct.unpack('<I',b[4:8])[0]))"
  ```
- **Nunca apague `/config.json` do LittleFS** (Wi-Fi). Use só `POST /api/config` com campos parciais e OTA normal em `POST /update`.
- **Toda chamada à API precisa do header `Host: <IP do aparelho>`** e nenhum `Origin` externo (proteção anti-DNS-rebinding).
- **Antes de OTA ou de apagar tema**, mude para `{"mode":"stocks"}` para liberar a heap; depois volte para `{"mode":"theme"}`.
- **Localização é dado pessoal do usuário**: não preencha lat/lon nem dê consentimento de localização sem ele pedir.

## 1. Ferramentas no PC (Windows)

- Python 3.12 global com `pip install pillow winrt-runtime winrt-Windows.Media.Control winrt-Windows.Storage.Streams winrt-Windows.Foundation winrt-Windows.Foundation.Collections`.
- PlatformIO num venv local: `python -m venv .venv` e `.venv\Scripts\pip install platformio==6.2.0`.
- Build (o cache da toolchain fica em `.platformio-core`, fora do git):
  ```bash
  PLATFORMIO_CORE_DIR="$PWD/.platformio-core" .venv/Scripts/pio.exe run -e smalltv
  ```
  Saída: `.pio/build/smalltv/firmware.bin`. O flash fica perto de 97%: qualquer recurso novo precisa ser enxuto.

## 2. Descobrir em que estado o aparelho está

Abra `http://<IP>/` ou `GET http://<IP>/api/status`:

- **Responde JSON com `"fw":"smalltv-mod"`** → já roda o mod. Se `version` não termina em `-agy`, vá ao passo 4.
- **Mostra a interface da GeekMagic (firmware `Ultra-V9.x`)** → aparelho de fábrica, comece no passo 3.
- **Aparece a rede `SmallTV-Setup`** → mod instalado sem Wi-Fi: conecte nela e configure o Wi-Fi 2.4 GHz pelo portal.

## 3. De fábrica para o smalltv-mod (só uma vez por aparelho)

O updater de fábrica do Ultra tem um slot pequeno ("Not Enough Space"), por isso são dois passos com o loader (detalhes em `docs/src/content/docs/getting-started/flashing.md`):

1. Baixe `smalltv-mod-loader.bin` e `smalltv-mod-firmware.bin` da [página de releases do upstream](https://github.com/giovi321/smalltv-mod/releases).
2. Em `http://<IP>/update` (interface de fábrica), envie o **loader**.
3. Conecte na rede aberta `SmallTV-Loader`, abra `http://192.168.4.1` e envie o **firmware**. Não desligue até aparecer a tela do smalltv-mod.
4. Ele sobe o portal `SmallTV-Setup`: configure o Wi-Fi. Anote o novo IP (aparece na tela). Fixe o IP no roteador (reserva DHCP), se possível.

## 4. Firmware `3.28.0-agy` por OTA

```bash
H="Host: <IP>"; U=http://<IP>
curl -s -H "$H" -H "Content-Type: application/json" -d '{"mode":"stocks"}' $U/api/config
curl -s -m 120 -H "$H" -F "firmware=@.pio/build/smalltv/firmware.bin" $U/update     # responde OK e reinicia
sleep 25; curl -s -H "$H" $U/api/status      # "version":"3.28.0-agy" e uptime baixo
```

Depois configure fuso e idioma (parcial, não apaga o Wi-Fi):

```bash
curl -s -H "$H" -H "Content-Type: application/json" -d '{"clock":{"tz":"America/Sao_Paulo","tzPosix":"<-03>3","lang":"pt"}}' $U/api/config
```

## 5. Tema de relógio `pixel-room-plus`

```powershell
python examples\themes\make_pixel_room_plus.py
python skills\smalltv-theme-clock\scripts\stheme.py build examples\themes\pixel-room-plus releases\pixel-room-plus.stheme
python skills\smalltv-theme-clock\scripts\stheme.py preview examples\themes\pixel-room-plus releases\preview.gif --time 2026-12-29T14:00:00 --seconds 60 --lang pt --scale 2
```

Instalar (um ID que já existe precisa ser apagado antes):

```bash
curl -s -H "$H" -H "Content-Type: application/json" -d '{"mode":"stocks"}' $U/api/config
curl -s -H "$H" -H "Content-Type: application/json" -d '{"id":"pixel-room-plus"}' $U/api/themes/delete   # só se já estiver instalado
curl -s -H "$H" -F "file=@releases/pixel-room-plus.stheme" $U/api/themes/install
curl -s -H "$H" -H "Content-Type: application/json" -d '{"id":"pixel-room-plus"}' $U/api/themes/select
curl -s -H "$H" -H "Content-Type: application/json" -d '{"mode":"theme","themeId":"pixel-room-plus"}' $U/api/config
```

Chuva/nublado na janela só aparece depois que o **usuário** definir a localização em *Clock & night mode* e marcar *Send the device location to api.open-meteo.com* no tema.

## 6. Apontar os bridges para o aparelho

Os dois scripts leem a variável `SMALLTV_HOST` (padrão `192.168.15.83`, o primeiro aparelho). Para um aparelho novo:

```powershell
setx SMALLTV_HOST <IP>
```

Feche e reabra os terminais/agentes depois. Cada bridge fala com **um** aparelho por vez.

## 7. Hooks dos agentes (tela de atividade)

- **Claude Code** (`~/.claude/settings.json`, mesclar sem apagar o resto): `UserPromptSubmit` → `python "<repo>/tools/smalltv_ai_bridge.py" --hook-claude running`; `Stop` → `... --hook-claude done`.
- **Antigravity** (`~/.gemini/config/hooks.json`): bloco `smalltv-activity` com `PreInvocation`, `PostToolUse` (matcher `*`) e `Stop` chamando `... --hook-agy` (exemplo completo em `HANDOFF_CLAUDE.md`, passo 4).
- Teste: `python tools\smalltv_ai_bridge.py --test claude` e `--test agy`. O visor mostra a tela do agente, pisca `DONE` e volta ao relógio após 12 s.

## 8. Spotify "tocando agora"

- Rodar na mão: `python tools\smalltv_spotify.py` (Spotify precisa estar **tocando**). Diagnóstico: `--list`. Teste sem Spotify: `--test --seconds 30`.
- Início automático com o Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\install_spotify_autostart.ps1` (cria `SmallTV Spotify.lnk` na pasta Inicializar e já inicia o bridge com `pythonw`). Log em `%TEMP%\smalltv_spotify.log`.
- Tela: capa 240×240 de fundo, relógio pequeno no topo central, título (rolando se longo), artista, barra verde e tempos. Ao pausar volta ao relógio; sem push por 12 s também. A tela de atividade dos agentes tem prioridade.
- API: `POST /api/np` (JSON `id,t,a,p,d,play`) e `POST /api/np/art?id=<id>&s=240` (multipart, 240×240 RGB565 little-endian).

## 9. Checklist final

- [ ] `api/status`: `version` `3.28.0-agy`, sem reboot inesperado (`uptime` crescendo), `heap` ~25-30 KB.
- [ ] Relógio `pixel-room-plus` fixo (`mode: theme`).
- [ ] `--test claude` / `--test agy` aparecem e voltam ao relógio.
- [ ] `smalltv_spotify.py --test` mostra a capa e volta ao relógio.
- [ ] Pergunte ao usuário se quer chuva (localização + consentimento) e o atalho de início automático.

## 10. Problemas já vistos

| Sintoma | Causa / solução |
|---|---|
| `Theme ID already installed` | Apague o tema antes (passo 5). |
| `Switch away from theme mode...` ao apagar | Mude para `mode: stocks` primeiro. |
| OTA falha ou reinicia no meio | Faltou `mode: stocks` antes do upload. |
| `Update error: ERROR[4]: Not Enough Space` | Aparelho ainda de fábrica: use o loader (passo 3). |
| API responde 403/recusa | Faltou `Host: <IP>` ou foi enviado `Origin`. |
| Spotify não aparece | `--list` mostra o que o Windows vê; o Spotify precisa estar tocando. Veja o log em `%TEMP%`. |
| Commit falha com `Author identity unknown` | Configure `user.name`/`user.email` só neste repositório (`git config user.name ...`). |
