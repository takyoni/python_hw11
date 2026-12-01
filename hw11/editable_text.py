"""Документ, который можно на время заблокировать от редактирования."""


class _Lock:
    """Контекст-менеджер, который возвращает метод locked()."""

    def __init__(self, doc):
        self._doc = doc

    def __enter__(self):
        self._doc._lock_depth += 1
        return self._doc

    def __exit__(self, exc_type, exc_value, tb):
        # Этот метод вызывается всегда, поэтому документ разблокируется
        # и после исключения в теле блока.
        self._doc._lock_depth -= 1
        # False значит, что исключение из блока идет дальше.
        return False


class EditableText:
    def __init__(self, text):
        self.text = text
        # Счетчик открытых блоков locked(), а не флаг (задание 3*).
        # Пока он больше нуля, документ заблокирован. Флаг при выходе
        # из внутреннего блока разблокировал бы документ раньше времени.
        self._lock_depth = 0

    def replace(self, old, new):
        """Заменяет в тексте все вхождения old на new."""
        if self._lock_depth:
            raise RuntimeError('документ заблокирован')
        self.text = self.text.replace(old, new)

    def locked(self):
        """Возвращает контекст-менеджер: внутри with документ менять нельзя."""
        return _Lock(self)


if __name__ == '__main__':
    doc = EditableText('кот и котенок')
    doc.replace('кот', 'пёс')
    assert doc.text == 'пёс и пёсенок'

    try:
        with doc.locked() as current:
            assert current is doc
            doc.replace('пёс', 'кот')
        assert False, 'ожидали RuntimeError'
    except RuntimeError as e:
        assert str(e) == 'документ заблокирован'

    assert doc.text == 'пёс и пёсенок'
    doc.replace('пёс', 'кот')
    assert doc.text == 'кот и котенок'

    try:
        with doc.locked():
            raise ValueError('ошибка в другом коде')
    except ValueError:
        pass
    doc.replace('котенок', 'щенок')
    assert doc.text == 'кот и щенок'

    # Свои проверки.

    # Если заменять нечего, текст не меняется.
    doc.replace('медведь', 'волк')
    assert doc.text == 'кот и щенок'

    # После разблокировки replace снова работает внутри следующего блока.
    with doc.locked():
        pass
    doc.replace('щенок', 'котенок')
    assert doc.text == 'кот и котенок'

    # Задание 3*. Вложенные блокировки.
    doc = EditableText('кот и котенок')
    with doc.locked():
        with doc.locked():
            try:
                doc.replace('кот', 'пёс')
                assert False, 'во внутреннем блоке документ заблокирован'
            except RuntimeError:
                pass
        # Внутренний блок закончился, но внешний еще идет.
        try:
            doc.replace('кот', 'пёс')
            assert False, 'документ должен оставаться заблокирован'
        except RuntimeError as e:
            assert str(e) == 'документ заблокирован'
        assert doc.text == 'кот и котенок'
    # Вышли из самого внешнего блока: теперь документ снова можно менять.
    doc.replace('котенок', 'щенок')
    assert doc.text == 'кот и щенок'

    # Если во внутреннем блоке было исключение и его поймали снаружи,
    # внешний блок продолжает держать блокировку.
    with doc.locked():
        try:
            with doc.locked():
                raise ValueError('ошибка во внутреннем блоке')
        except ValueError:
            pass
        try:
            doc.replace('щенок', 'котенок')
            assert False, 'документ должен оставаться заблокирован'
        except RuntimeError:
            pass
    doc.replace('щенок', 'котенок')
    assert doc.text == 'кот и котенок'

    print('задание 2: OK')
    print('задание 3*: OK')
