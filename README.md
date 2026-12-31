# Roleta do Cheers (3D)

Roleta de prémios para a TV do Cheers O Bar, com aspecto de roda verdadeira em cima do balcão.

## Funcionamento (igual à roleta anterior)

- 12 fatias iguais: 3× "3 finos", 2× "1 fino", 1× "Régua", 6× "Tenta outra vez" (50% de prémio).
- Qualquer tecla do comando ou clique faz girar (6 s). `?som=0` desliga o som.
- O ecrã do prémio fecha com OK (ou qualquer tecla) ou sozinho ao fim de 15 s (`OVERLAY_MS`).
- Modo DEMO: ao fim de 1 minuto sem uso a roda gira sozinha, sem som e sem prémio, e repete a cada 20 s (`IDLE_MS`, `DEMO_EVERY_MS` em `src/App.tsx`).
- Sempre ligada: vídeo invisível em loop + Wake Lock, a tecla Voltar não sai da página, e a página recarrega sozinha se der erro.
- A fatia é sorteada antes de a roda arrancar. A travagem, os pinos e o balanço final (`src/spinMotion.ts`) são só animação.

## Como é que isto corre numa TV fraca

O bar, a madeira, o latão, a luz e os reflexos foram calculados uma vez por ray tracing (Blender/Cycles) e são imagens. A TV só desenha o que roda:

- `src/wheelGL.ts`: WebGL sem bibliotecas. A face com a luz do bar por cima e uma malha de ~32 mil triângulos (pinos, letras, carica) que reflecte o bar enquanto gira.
- `src/wheel2d.ts`: versão de reserva só com imagens e transformações 2D, quase igual à vista.
- A roleta mede-se a cada volta e desce sozinha de nível se for lenta: 3D completo, 3D com menos resolução, imagens. O nível fica guardado na TV.
- Para forçar um nível: `?modo=3d`, `?modo=leve` ou `?modo=2d`. Para voltar a medir do princípio: `?modo=auto`.

## Refazer as imagens

Precisa de Python 3.13 (`pip install bpy pillow fonttools brotli`), Node com Playwright, e os tipos de letra Bebas Neue, Oswald 600 e Outfit 700 em `.ttf` na pasta `$CHEERS_CACHE/fonts`.

    export CHEERS_CACHE=$PWD/.render-cache   # com as pastas fonts, tex e out
    cd scripts/cheers3d
    node signs.cjs
    for s in facebase icons ao; do python scene.py $s 64; done
    node face.cjs
    for s in export beauty matcaps light gloss flap plate result_3 result_1 result_R result_T; do python scene.py $s 96; done
    python pack.py

`python scene.py preview 24 0.5` faz uma prova rápida de tudo junto.
