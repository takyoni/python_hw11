"""Временная подмена атрибутов объекта."""

from contextlib import contextmanager


def _remember(obj, name):
    """Возвращает (был ли атрибут своим у объекта, его старое значение)."""
    if hasattr(obj, '__dict__'):
        own = vars(obj)
        return name in own, own.get(name)
    # У объекта со __slots__ словаря нет, значения лежат в слотах.
    # Прочитать пустой слот нельзя, поэтому просто проверяем, есть ли атрибут.
    return hasattr(obj, name), getattr(obj, name, None)


def _restore(obj, saved, changed):
    """Возвращает прежнее состояние атрибутам из списка changed."""
    for name in reversed(changed):
        was_own, old_value = saved[name]
        if was_own:
            setattr(obj, name, old_value)
        else:
            # Атрибута у объекта не было. Если записать в него старое значение,
            # оно затенит атрибут класса. Поэтому атрибут удаляем.
            delattr(obj, name)


# Почему недостаточно сохранить old_value = getattr(obj, name), а потом
# сделать setattr(obj, name, old_value).
# getattr ищет атрибут по всей цепочке: сначала в экземпляре, потом в классе,
# поэтому для Settings.debug он вернет False из класса, хотя в самом
# экземпляре такого атрибута нет. После setattr(obj, name, old_value)
# у экземпляра появится собственный атрибут debug, он затенит атрибут класса,
# и объект перестанет видеть изменения Settings.debug. Поэтому запоминаем
# не только значение, но и был ли атрибут именно в экземпляре: если был,
# возвращаем значение, а если нет, удаляем атрибут через delattr.
@contextmanager
def temporary_attrs(obj, **changes):
    """На время блока with подменяет атрибуты объекта, потом все возвращает."""
    saved = {name: _remember(obj, name) for name in changes}
    changed = []
    try:
        for name, value in changes.items():
            setattr(obj, name, value)
            changed.append(name)
        yield obj
    finally:
        _restore(obj, saved, changed)


if __name__ == '__main__':
    class Settings:
        debug = False

        def __init__(self):
            self.timeout = 10

    s = Settings()
    with temporary_attrs(s, timeout=1, debug=True, region='eu') as current:
        assert current is s
        assert (s.timeout, s.debug, s.region) == (1, True, 'eu')

    assert s.timeout == 10
    assert s.debug is False
    assert not hasattr(s, 'region')
    assert 'debug' not in vars(s)

    try:
        with temporary_attrs(s, timeout=0):
            raise RuntimeError('упали')
    except RuntimeError:
        pass
    assert s.timeout == 10

    class Slotted:
        __slots__ = ('a',)

        def __init__(self):
            self.a = 1

    sl = Slotted()
    try:
        with temporary_attrs(sl, a=2, b=3):
            assert False, 'тело не должно выполниться'
    except AttributeError:
        pass
    assert sl.a == 1

    # Свои проверки.

    # Атрибут класса не меняется: у другого объекта он остается прежним.
    other = Settings()
    with temporary_attrs(s, debug=True):
        assert s.debug is True and other.debug is False
        assert Settings.debug is False
    assert s.debug is False and 'debug' not in vars(s)

    # Если значение меняют еще и внутри блока, вернется все равно прежнее.
    with temporary_attrs(s, timeout=1):
        s.timeout = 2
    assert s.timeout == 10

    # Прежнее значение None это значение, а не «атрибута не было».
    s.name = None
    with temporary_attrs(s, name='Anna'):
        assert s.name == 'Anna'
    assert s.name is None and 'name' in vars(s)
    del s.name

    # Атрибут экземпляра, который затеняет атрибут класса, возвращается на место.
    shadowed = Settings()
    shadowed.debug = True
    with temporary_attrs(shadowed, debug=False):
        assert shadowed.debug is False
    assert shadowed.debug is True and 'debug' in vars(shadowed)

    # У объекта со __slots__ пустой слот после блока снова пустой.
    class TwoSlots:
        __slots__ = ('a', 'b')

        def __init__(self):
            self.a = 1

    sl2 = TwoSlots()
    with temporary_attrs(sl2, a=5, b=6):
        assert (sl2.a, sl2.b) == (5, 6)
    assert sl2.a == 1 and not hasattr(sl2, 'b')

    print('задание 1: OK')
