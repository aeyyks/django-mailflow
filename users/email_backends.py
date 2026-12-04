from django.core.mail.backends.console import EmailBackend


class ReadableConsoleEmailBackend(EmailBackend):
    def write_message(self, message):
        msg = message.message()
        self.stream.write(f"Кому: {', '.join(message.to)}\n")
        self.stream.write(f"Тема: {message.subject}\n")
        self.stream.write(f"Текст:\n{message.body}\n")
        self.stream.write("-" * 79 + "\n")
