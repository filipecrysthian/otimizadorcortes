import sys
from collections import Counter

class CutOptimizer:
    def __init__(self, material_length, pieces, kerf=0, stock=500):
        self.material_length = material_length
        self.kerf = kerf
        self.stock = stock
        self.piece_counts = self._normalize_pieces(pieces)
        self.bars = []

    def _normalize_pieces(self, pieces):
        piece_counts = {}
        if not pieces or not isinstance(pieces, list):
            raise ValueError("Lista de peças inválida.")

        for p in pieces:
            if isinstance(p, int):
                piece_counts[p] = piece_counts.get(p, 0) + 1
            elif isinstance(p, (list, tuple)) and len(p) == 2:
                length, qty = p
                piece_counts[length] = piece_counts.get(length, 0) + qty
            else:
                raise ValueError(f"Formato de peça inválido: {p}")
        
        print(f"Peças únicas: {list(piece_counts.keys())}", file=sys.stderr)
        return piece_counts

    def optimize(self):
        all_pieces = []
        for length, qty in self.piece_counts.items():
            all_pieces.extend([length] * qty)

        all_pieces.sort(reverse=True)
        bars = []

        # Distribuição das peças nas barras
        for piece in all_pieces:
            placed = False
            for bar in bars:
                total_length = sum(bar['pieces']) + (len(bar['pieces']) - 1) * self.kerf
                if total_length + piece + self.kerf <= self.material_length:
                    bar['pieces'].append(piece)
                    placed = True
                    break
            if not placed:
                bars.append({'pieces': [piece], 'remaining': self.material_length - piece})

        # Calcula desperdício
        for bar in bars:
            used_length = sum(bar['pieces']) + (len(bar['pieces']) - 1) * self.kerf
            bar['remaining'] = self.material_length - used_length

        # --- AGRUPAMENTO DE BARRAS IDÊNTICAS ---
        pattern_counter = Counter()
        pattern_map = {}
        for bar in bars:
            key = (tuple(sorted(bar['pieces'])), bar['remaining'])
            pattern_counter[key] += 1
            pattern_map[key] = bar

        grouped_bars = []
        formatted_bars = []
        for i, (key, count) in enumerate(pattern_counter.items(), start=1):
            bar_info = pattern_map[key]
            segmentos_agrupados = []
            for length, qty in Counter(bar_info['pieces']).items():
                segmentos_agrupados.append({'comprimento': length, 'quantidade': qty})

            grouped_bars.append({
                'barra': i,
                'repeticao': count,
                'segmentos': segmentos_agrupados,
                'desperdicio': bar_info['remaining']
            })

            # Formatação estilo desejado
            segmentos_texto = " | ".join([f"Segmento {idx + 1} - {seg['comprimento']} x {seg['quantidade']}"
                                          for idx, seg in enumerate(segmentos_agrupados)])
            formatted_bars.append(
                f"Barra {i} - Repetição (x{count})\n{segmentos_texto} | Desperdício - {bar_info['remaining']}mm")

        total_used = sum(sum(bar['pieces']) + (len(bar['pieces']) - 1) * self.kerf for bar in bars)
        total_cuts = sum(len(bar['pieces']) for bar in bars)
        efficiency = (total_used / (len(bars) * self.material_length)) * 100 if bars else 0
        total_waste = sum(bar['remaining'] for bar in bars)

        return {
            'bars': grouped_bars,
            'formatted_bars': formatted_bars,
            'material_total': len(bars) * self.material_length,
            'bars_needed': len(bars),
            'material_used': total_used,
            'total_waste': total_waste,
            'total_cuts': total_cuts,
            'efficiency': efficiency
        }


def optimize_cuts(material_length, pieces, kerf=0, stock=500):
    print(f"Iniciando otimização com material_length={material_length}, pieces={pieces}, kerf={kerf}, stock={stock}", file=sys.stderr)
    optimizer = CutOptimizer(material_length, pieces, kerf, stock)
    result = optimizer.optimize()
    print(f"Resultado da otimização: {result}", file=sys.stderr)
    return result
