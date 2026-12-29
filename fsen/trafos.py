"""Transformadores em paralelo no pedido (v1.64.0): quantidade × potência de cada um.

`trafo_kva` continua sendo a potência TOTAL (soma) e `trafo_z_pct` a impedância de cada um na própria base – para N iguais em
paralelo isso dá a mesma impedância na barra. O que muda com a quantidade: a potência unitária (R/X, Z mínima da IEC 60076-5), os
textos e o ATP, que recebe um ramo por transformador.

Transformadores DIFERENTES em paralelo vão em `trafos_det` (um item por unidade, vindo da rede da proteção). `trafo_kva` é a soma e
`trafo_z_pct` a impedância do conjunto na base da soma, para o curto; o ATP usa cada um com os seus dados. Se alguém mudar a
potência total ou a impedância à mão, os valores deixam de bater e a lista é ignorada."""


def z_paralelo(itens) -> float:
    """Impedância (%) de transformadores em paralelo na base da soma das potências; itens = [(kVA, Z %), ...]."""
    it = [(float(k), float(z)) for k, z in itens]
    return sum(k for k, _ in it) / sum(k / z for k, z in it)


class TrafosParalelo:
    """Propriedades comuns aos pedidos (filtro ativo e banco). Usa trafo_kva (total) e trafo_qtd (unidades iguais)."""

    @property
    def trafo_n(self) -> int:
        return max(1, int(getattr(self, "trafo_qtd", 1) or 1))

    @property
    def trafos_dif(self) -> list:
        """Lista dos transformadores diferentes, se informada e coerente com a potência total; senão []."""
        d = list(getattr(self, "trafos_det", None) or [])
        ok = len(d) > 1 and abs(sum(float(t["kva"]) for t in d) - float(self.trafo_kva)) < 1.0
        ok = ok and abs(z_paralelo([(t["kva"], t["z_pct"]) for t in d]) / float(self.trafo_z_pct or 1e9) - 1) < 0.03   # Z mudada à mão
        return d if ok else []

    @property
    def trafo_un_kva(self) -> float:
        """Potência de cada transformador (kVA); com transformadores diferentes, a do maior."""
        if self.trafos_dif:
            return max(float(t["kva"]) for t in self.trafos_dif)
        return float(self.trafo_kva) / self.trafo_n

    @property
    def trafo_txt(self) -> str:
        """'1000 kVA', '2 × 1000 kVA' ou '1000 + 750 kVA' (serve para PT e EN)."""
        if self.trafos_dif:
            return " + ".join(f"{float(t['kva']):g}" for t in self.trafos_dif) + " kVA"
        return (f"{self.trafo_n} × " if self.trafo_n > 1 else "") + f"{self.trafo_un_kva:g} kVA"
