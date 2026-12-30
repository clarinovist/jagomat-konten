"""Galat yang pesannya boleh ditampilkan ke pengguna."""


class Galat(Exception):
    def __init__(self, status: int, pesan: str):
        super().__init__(pesan)
        self.status = status
        self.pesan = pesan


def tidak_ada(apa: str) -> Galat:
    return Galat(404, f"{apa} tidak ditemukan.")
