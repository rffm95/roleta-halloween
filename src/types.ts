export interface Prize {
  id: number;
  label: string;
  award?: string;
  isWin: boolean;
  photo: string;        // fotografia do ecrã de resultado (public/assets/3d)
  shout?: string;
}

// Mesmos prémios, ordem e probabilidades da roleta que está no ar:
// 3 x "3 finos", 2 x "1 fino", 1 x "Régua" e 6 x "Tenta outra vez" (12 fatias iguais).
// A ordem tem de bater com SLICES em scripts/cheers3d/scene.py: a fatia i ocupa i*30..(i+1)*30 graus.
const TRY: Omit<Prize, 'id'> = { label: 'Tenta outra vez', isWin: false, photo: 'lose.jpg' };
const THREE: Omit<Prize, 'id'> = { label: '3 finos', award: '3 finos', isWin: true, photo: 'win3.jpg', shout: 'Ganhaste' };
const ONE: Omit<Prize, 'id'> = { label: '1 fino', award: '1 fino', isWin: true, photo: 'win1.jpg', shout: 'Ganhaste' };
const TOP: Omit<Prize, 'id'> = { label: 'Régua', award: 'Régua', isWin: true, photo: 'winR.jpg', shout: 'Prémio máximo' };

export const PRIZES: Prize[] = [THREE, TRY, THREE, TRY, ONE, TRY, TOP, TRY, THREE, TRY, ONE, TRY].map((p, id) => ({ ...p, id }));

export const MISSES = ['Quase!', 'Por um pino!', 'Copo vazio!', 'Foi por pouco!'];

export const asset = (file: string) => `${import.meta.env.BASE_URL}assets/${file}`;
