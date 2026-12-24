# Roleta Cheers — Futebol & Padel · Edição de Natal

Roleta de prémios para a TV do Cheers O Bar (Sports & Cocktail Bar).

- Mesmos prémios e probabilidades da roleta original: 12 fatias iguais, 3× "3 finos", 2× "1 fino", 1× "Régua", 6× "Tenta outra vez" (50% de prémio).
- Qualquer tecla do comando ou clique faz girar. `?som=0` desliga o som.
- Visual premium: bolas, raquetes, baliza, aro dourado e cenário são modelos 3D (three.js) renderizados uma única vez para imagens em `public/assets/`. A TV não corre 3D nenhum: só mostra imagens e roda uma delas com uma transformação CSS.
- Para regenerar as imagens: `npm i --no-save three@0.169.0 && node scripts/render-3d.cjs && node scripts/compose-assets.cjs` (precisa de Playwright/Chromium).

- Edição de Natal: cenário nevado com árvores de Natal, prendas e luzes, Pai Natal 3D, gorros, azevinho e aro às riscas de bengala doce. A neve a cair e as luzes a piscar são CSS (só `transform`/`opacity`).

Versões anteriores: branch `futebol-padel-2026` (sem Natal), `desporto-2026` (desporto variado) e `halloween-2026`.

- Sempre ligada na TV: vídeo invisível em loop + Wake Lock para a TV não entrar em proteção de ecrã, a tecla Voltar do comando não sai da página, e se a página der erro recarrega sozinha.
- Modo DEMO: ao fim de 1 minuto sem uso a roleta gira sozinha (sem som, sem prémio, com a etiqueta "MODO DEMO") e repete a cada 20 s até alguém carregar numa tecla. Valores em `src/App.tsx` (`IDLE_MS`, `DEMO_EVERY_MS`).
- O ecrã do prémio fecha com OK (ou qualquer tecla) ou sozinho ao fim de 15 s (`OVERLAY_MS`).
