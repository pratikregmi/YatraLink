from typing import Protocol


class Mailer(Protocol):
    def send(self, *, recipient: str, subject: str, body: str) -> None:
        ...


class ConsoleMailer:
    def send(self, *, recipient: str, subject: str, body: str) -> None:
        print(f'[mail:console] to={recipient} subject={subject} body={body}')
