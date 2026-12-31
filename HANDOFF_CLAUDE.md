# Handoff & Contexto Completo — Projeto SmallTV-Ultra (`smalltv-mod` Custom + AI Hooks)

> **Para colar no Claude / nova sessão:**
> *"Leia o arquivo `HANDOFF_CLAUDE.md` na raiz deste projeto (`c:\Users\User\Documents\Pessoal\smalltv-ultra\HANDOFF_CLAUDE.md`) e continue exatamente da seção **'O Que Falta Executar (Próximos 4 Passos)'**."*

---

## 1. Ambiente, Hardware e Cuidados Críticos

- **Dispositivo físico:** GeekMagic **SmallTV-Ultra** (chip **ESP-12F / ESP8266**, 4 MB Flash, tela IPS **ST7789 240×240**).
- **IP fixo/atual na rede local:** `http://192.168.15.83/` (Wi-Fi 2.4 GHz conectado, RSSI `-32 dBm`).
- **ATENÇÃO CRÍTICA DE HARDWARE:** A porta **USB-C externa do SmallTV-Ultra é apenas de energia (power-only, sem linha de dados USB)**. Este PC Windows está conectado via **cabo Ethernet (sem placa Wi-Fi)**.
  - **NUNCA** envie binários de ESP32/C2, `.bin.gz`, ou imagens sem checar o cabeçalho `0xE9`, entry point `0x4010xxxx` e CRC `elf2bin` do ESP8266.
  - **NUNCA** apague ou sobrescreva as credenciais de Wi-Fi em `/config.json` do LittleFS (use atualizações parciais em `POST /api/config` e OTA normal em `POST /update`, que preservam o LittleFS intacto!).
  - **Header HTTP obrigatório na API do `smalltv-mod`:** O servidor Web do `smalltv-mod` possui proteção anti-DNS-rebinding (`guardRequest()`), exigindo `Host: 192.168.15.83` (e sem header `Origin` externo).
- **Backup de fábrica salvo localmente:**
  - `releases/FW-Smalltv-Ultra-V9.0.50-STOCK-BACKUP.bin` (MD5 verificado: `a5fe50093ada3c2637225bbf306a62c3`).
- **Ferramentas locais já instaladas no Windows:**
  - `python` global (`C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe`, Python 3.12.10) **já possui `Pillow 13.0.0`** instalado (use o `python` global para rodar scripts de imagem/tema!).
  - `.venv` local (`c:\Users\User\Documents\Pessoal\smalltv-ultra\.venv\Scripts\python.exe`) possui **`platformio==6.2.0`**.
  - A toolchain completa do ESP8266 (`espressif8266 @ 4.2.1`, `xtensa-lx106-elf`, `ArduinoJson 7.4.3`, `GFX Library 1.6.9`, etc.) já está baixada em `c:\Users\User\Documents\Pessoal\smalltv-ultra\.platformio-core`.
  - Para compilar via PlatformIO usando esse cache local: defina `PLATFORMIO_CORE_DIR=c:\Users\User\Documents\Pessoal\smalltv-ultra\.platformio-core` e rode `.venv\Scripts\pio.exe run -e smalltv`.

---

## 2. Estado Atual do Dispositivo (`http://192.168.15.83/`)

- Já foi migrado do firmware original `Ultra-V9.0.54` (via `smalltv_loader`) para o **`giovi321/smalltv-mod` v3.28.0** oficial.
- Fuso horário já configurado e sincronizado via NTP: `"tz": "America/Sao_Paulo"`, `"tzPosix": "<-03>3"`, `"lang": "pt"`.
- O tema básico `pixel-room` está instalado e o modo atual está em `carousel` (`10s`), aguardando a atualização para o novo firmware `3.28.0-agy` e o novo tema `pixel-room-plus`.

---

## 3. Objetivo Final Pedido pelo Usuário

1. **Integração dupla (Claude Code + Antigravity juntos):** ambos os agentes neste PC devem acionar o SmallTV automaticamente quando estiverem trabalhando.
2. **Tela de Usage (`Claude / Antigravity`) SOMENTE sob demanda (em atividade):**
   - Em repouso (sem prompts rodando), o SmallTV deve ficar **100% do tempo na tela do Relógio** (sem carrossel fixo alternando à toa).
   - Assim que chegar um push de atividade (`POST /api/activity?state=running&agent=agy|claude`), o SmallTV interrompe o relógio e exibe a tela de Usage com o cabeçalho dinâmico (`AGY AI / ANTIGRAVITY` ou `CLAUDE / CLAUDE CODE`), os 3 pontinhos laranjas animados e as barras de uso `5h` e `7d`.
   - Ao terminar (`state=done`), o SmallTV pisca `DONE` em laranja por 1,5s, mantém o resumo com o selo `DONE` por **12 segundos** (`USAGE_OVERLAY_DONE_MS = 12000UL`) e **volta sozinho para o Relógio**!
3. **Novo Tema de Relógio `pixel-room-plus`:**
   - **Animais rotativos na mesa** (trocando a cada 10s sem piscar a tela, via `spec: 2` `bind.frame` + `group: 4` em `time.second`): **Gato, Cachorro, Tartaruga, Sapo, Águia e Capivara** (4 frames animados cada = 24 frames).
   - **Fundo da janela responsivo ao horário do dia** (via `bind.frame` em `time.hour`): 6 cenas externas em pixel art (**Madrugada** `00h`, **Amanhecer** `05h`, **Manhã** `07h`, **Tarde** `12h`, **Pôr do Sol** `17h`, **Noite com prédios acesos** `19h`) vistas através dos vidros transparentes da janela, além de uma **luminária de mesa** que acende automaticamente à noite (`18h–06h`) e apaga de dia (`07h–17h`).

---

## 4. O Que JÁ FOI FEITO e Compilado no Repositório

1. **Modificações C++ do Firmware (`3.28.0-agy`) — CONCLUÍDAS E COMPILADAS:**
   - `src/config.h`: adicionados `USAGE_OVERLAY_RUN_MS` (3 min) e `USAGE_OVERLAY_DONE_MS` (12s).
   - `src/features/usage/UsageClient.h` e `UsageClient.cpp`: `enum UsageAgent` (`AGENT_BOTH`, `AGENT_CLAUDE`, `AGENT_AGY`), `usageSetActivity(state, agent)` (aceita `?agent=agy|antigravity|claude`), `usageAgent()` e `usageOverlayActive()`. Também aceita `"agent"` no JSON de `POST /api/usage`.
   - `src/features/usage/UsageMode.h` e `UsageMode.cpp`: cabeçalho dinâmico (`AGY AI` + subtítulo `ANTIGRAVITY` ou `CLAUDE` + `CLAUDE CODE`), `freeForRequest()` resetando `lastAct_ = ACT_IDLE` para que todo novo `DONE` dispare o flash laranja, e renderização ativa enquanto `usageOverlayActive()` estiver ativo.
   - `src/WebPortal.cpp`: rota `POST /api/activity` ajustada para usar `guardRequest()` (como `/api/usage`, funcionando sem senha Digest) e repassando `server.arg("agent")`.
   - `src/main.cpp`: overlay automático de `g_usageMode` sobre o modo ativo (`MODE_THEME`) enquanto `usageOverlayActive()` for verdadeiro, liberando a memória do tema (`freeForRequest()`) ao entrar e restaurando o relógio (`restore = true` -> `m->wake(g_settings)`) ao sair.
   - `platformio.ini`: flags `-D FW_NO_GITHUB_UPDATE` e `-D FW_VERSION_SUFFIX=\"-agy\"` em `[env:smalltv]`.
   - **Binário já compilado e validado:** `releases/smalltv-mod-firmware-agy.bin` (`1.009.280 bytes`, entry `0x4010f480`, CRC8266 `0xe144f962`, RAM `53.4%`, Flash `96.2%`).

2. **Gerador do Tema `pixel-room-plus` — JÁ ESCRITO:**
   - `examples/themes/make_pixel_room_plus.py`: script Python + Pillow completo que gera `examples/themes/pixel-room-plus/` (`theme.json` spec 2 + 6 janelas + `room.png` com recorte RGBA transparente + luminária + 24 frames dos 6 animais).

3. **Script Bridge de Hooks (Antigravity + Claude Code) — JÁ ESCRITO:**
   - `tools/smalltv_ai_bridge.py`: handler zero-latency (cria processo filho `DETACHED_PROCESS | CREATE_NO_WINDOW` no Windows e retorna em <25ms) compatível com:
     - `--hook-agy` (lê `stdin` JSON do Antigravity e imprime estritamente o protojson esperado para `PreInvocation`, `PostToolUse` e `Stop`);
     - `--hook-claude running|done` (para hooks do Claude Code, lendo uso OAuth real de `~/.claude/.credentials.json` se disponível, com fallback para contador rolling 5h/7d em `~/.gemini/smalltv_ai_usage.json`);
     - `--test agy` e `--test claude` para teste imediato na tela.

---

## 5. O Que Falta Executar (Próximos 4 Passos)

### Passo 1 — Enviar o firmware customizado `3.28.0-agy` via OTA para `192.168.15.83`
1. Antes do upload OTA no ESP8266, mude temporariamente o modo para liberar a heap do tema em execução (`POST http://192.168.15.83/api/config` com `{"mode":"stocks"}`), garantindo folga para o buffer OTA de 4 KB (`UpdateBuffer.h`).
2. Faça `POST http://192.168.15.83/update` (`multipart/form-data`, campo `firmware`, arquivo `releases/smalltv-mod-firmware-agy.bin`, header `Host: 192.168.15.83`).
3. Aguarde ~15–20s o reboot e confirme em `GET http://192.168.15.83/api/status` que `"version"` agora retorna **`"3.28.0-agy"`**.

### Passo 2 — Gerar, validar e inspecionar visualmente o tema `pixel-room-plus.stheme`
1. Execute com o Python global (que tem Pillow):
   ```powershell
   python examples\themes\make_pixel_room_plus.py
   python skills\smalltv-theme-clock\scripts\stheme.py build examples\themes\pixel-room-plus releases\pixel-room-plus.stheme
   ```
2. Gere previews com `stheme.py preview` em horários variados (ex.: `2026-12-29T02:00:05`, `2026-12-29T06:00:15`, `2026-12-29T10:00:25`, `2026-12-29T14:00:35`, `2026-12-29T18:00:45`, `2026-12-29T21:00:55`) para inspecionar as 6 janelas e os 6 animais. Se algum detalhe visual precisar de ajuste fino, ajuste `make_pixel_room_plus.py` e reempaquete.

### Passo 3 — Instalar `pixel-room-plus.stheme` no SmallTV e fixar o modo Relógio (`theme`)
1. Instale o pacote via `POST http://192.168.15.83/api/themes/install` (multipart, campo `file`, arquivo `releases/pixel-room-plus.stheme`).
2. Selecione via `POST http://192.168.15.83/api/themes/select` com `{"id":"pixel-room-plus"}`.
3. Configure o aparelho para ficar fixo no Relógio quando ocioso (`POST http://192.168.15.83/api/config`):
   ```json
   {
     "mode": "theme",
     "themeId": "pixel-room-plus",
     "clock": {
       "tz": "America/Sao_Paulo",
       "tzPosix": "<-03>3",
       "lang": "pt"
     }
   }
   ```
4. (Opcional) Remova o `pixel-room` antigo via `POST /api/themes/delete` (`{"id":"pixel-room"}`) para deixar ~950 KB livres no LittleFS.

### Passo 4 — Registrar Hooks Globais (Antigravity + Claude Code) e Testar ao Vivo
1. **Antigravity (`C:\Users\User\.gemini\config\hooks.json` e/ou `.agents\hooks.json`):**
   Mesclar sem sobrescrever configurações existentes:
   ```json
   {
     "smalltv-activity": {
       "PreInvocation": [
         {
           "type": "command",
           "command": "python \"c:/Users/User/Documents/Pessoal/smalltv-ultra/tools/smalltv_ai_bridge.py\" --hook-agy",
           "timeout": 5
         }
       ],
       "PostToolUse": [
         {
           "matcher": "*",
           "hooks": [
             {
               "type": "command",
               "command": "python \"c:/Users/User/Documents/Pessoal/smalltv-ultra/tools/smalltv_ai_bridge.py\" --hook-agy",
               "timeout": 5
             }
           ]
         }
       ],
       "Stop": [
         {
           "type": "command",
           "command": "python \"c:/Users/User/Documents/Pessoal/smalltv-ultra/tools/smalltv_ai_bridge.py\" --hook-agy",
           "timeout": 5
         }
       ]
     }
   }
   ```
2. **Claude Code (`C:\Users\User\.claude\settings.json`):**
   Mesclar em `"hooks"` (`UserPromptSubmit` -> `--hook-claude running` e `Stop` -> `--hook-claude done`).
3. **Teste ao vivo no visor:**
   ```powershell
   python tools\smalltv_ai_bridge.py --test agy
   python tools\smalltv_ai_bridge.py --test claude
   ```
   Verificar se o SmallTV sai do relógio `pixel-room-plus`, mostra `AGY AI` / `CLAUDE` com os pontinhos pulando, pisca `DONE` e após 12 segundos retorna automaticamente para o relógio com os animais e a janela dinâmica!

---

## 6. Status (2026-12-29) — Os 4 passos foram concluídos

- OTA feito: o aparelho roda `3.28.0-agy`.
- Tema `pixel-room-plus` v1.3.0 instalado e fixo no relógio (`mode: theme`). O `pixel-room` antigo foi removido.
  - Menina pixelada (óculos estilo Bayonetta, suéter oliva, camisa de bolinhas, jeans) que muda de ação a cada 5s (camada `girl`, 12 grupos de 4 frames ligados a `time.second`).
  - Animais (10s cada): gato preto, dois lhasa apsos brancos de pelo curto (a fêmea com pito, o macho com gravata), leopard gecko, jiboia arco-íris, carcará e capivara.
  - Luminária no canto direito da mesa. A janela muda pelo horário (6 cenas).
  - Chuva/nublado na janela pela fonte `wx` (Open-Meteo, HTTP, `location: true`). **Só funciona depois que o usuário define a localização em "Clock & night mode" e marca "Send the device location to api.open-meteo.com" no tema.**
- Os hooks estão registrados em `~/.gemini/config/hooks.json` (Antigravity) e `~/.claude/settings.json` (Claude Code).
- Para atualizar o tema, o mesmo ID precisa ser removido antes: mudar `mode` para `stocks`, `POST /api/themes/delete`, instalar, selecionar e voltar para `mode: theme`.

## 7. Status (2026-12-31) — Spotify "tocando agora"

- Firmware `3.28.0-agy` ganhou a tela de música (`src/features/usage/NowPlaying.*`, rotas `/api/np` e `/api/np/art`). Layout escolhido pelo usuário: capa 240×240 de fundo, relógio pequeno no topo central, título/artista/barra/tempos embaixo.
- Bridge no PC: `tools/smalltv_spotify.py` (lê a sessão de mídia do Windows, sem login no Spotify). Inicia com o Windows pelo atalho criado por `tools/install_spotify_autostart.ps1`.
- Para configurar **outro aparelho** do zero, siga `NOVO_APARELHO.md`.
