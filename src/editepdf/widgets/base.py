"""Base comum aos widgets: tema injetado e registro de dica.

`Base` é um mixin — não define ``__init__``, então não briga com o ``__init__``
do ``tk.Frame``/``tk.Label`` via MRO. Quem herda fixa o tema injetado em
``self.t`` (antes de usar) e ``self._dicas`` depois de ``super().__init__()``.

O tema chega **injetado** (parâmetro ``tema`` do widget). Sem injeção, o widget
cai em ``tema.tema_ativo`` como padrão — mas quem decide é o compositor
(``app.py``), não uma leitura global escondida a cada acesso.
"""

from __future__ import annotations


class Base:
    # Preenchido por quem herda: self.t = tema injetado; self._dicas = agendador.
    t = None
    _dicas = None

    def _dica(self, widget, texto: str) -> None:
        """Registra um tooltip, se um agendador de dicas foi injetado."""
        if self._dicas is not None:
            self._dicas.registrar(widget, texto)
