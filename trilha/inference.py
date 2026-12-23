"""Recibo de uso sem presumir medições que o provedor não informou."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Receipt:
    answer: str
    units: int
    input_tokens: int | None = None
    output_tokens: int | None = None

    def __iter__(self):
        # Compatibilidade com chamadas que consumiam apenas (resposta, unidades).
        yield self.answer
        yield self.units


def receipt(answer, total, input_tokens=None, output_tokens=None):
    if type(total) is not int or total <= 0:
        raise ValueError("Uso inválido")
    if input_tokens is not None and (
        type(input_tokens) is not int or not 0 <= input_tokens <= total
    ):
        raise ValueError("Uso inválido")
    if output_tokens is not None and (
        type(output_tokens) is not int or not 0 <= output_tokens <= total
    ):
        raise ValueError("Uso inválido")
    if (
        input_tokens is not None
        and output_tokens is not None
        and input_tokens + output_tokens != total
    ):
        raise ValueError("Uso divergente")
    return Receipt(answer, total, input_tokens, output_tokens)
