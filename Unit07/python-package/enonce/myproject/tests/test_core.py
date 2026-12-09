from myproject import add_numbers   # comme le ferait un vrai utilisateur : le paquet doit être INSTALLÉ


def test_add_numbers():
    assert add_numbers(2, 3) == 5
