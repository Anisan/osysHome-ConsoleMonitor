import sys
import os
import threading
import time
import logging
from app.core.main.BasePlugin import BasePlugin


class ConsoleStreamCapture:
    """Класс для перехвата потоков консоли"""

    def __init__(self, original_stream, callback):
        self.original_stream = original_stream
        self.callback = callback

    def write(self, text):
        # Записываем в оригинальный поток
        self.original_stream.write(text)
        self.original_stream.flush()

        # Отправляем через callback
        if text.strip():
            self.callback(text.strip())

    def flush(self):
        self.original_stream.flush()

    def __getattr__(self, name):
        return getattr(self.original_stream, name)


class ConsoleMonitor(BasePlugin):
    def __init__(self, app):
        super().__init__(app, "ConsoleMonitor")
        self.title = "Console Monitor"
        self.description = "Мониторинг консольного вывода приложения"
        self.category = "System"
        self.actions = ["cycle"]

        # Состояние мониторинга
        self.is_monitoring = False
        self.is_send_data = True

        # Буфер для хранения вывода
        self.output_buffer = []
        self.max_buffer_size = 1000
        self.buffer_lock = threading.Lock()

        # Оригинальные потоки и перехватчики
        self.original_stdout = None
        self.original_stderr = None
        self.stdout_capture = None
        self.stderr_capture = None

        # Для monkey patching
        self.original_write = None
        self.original_emit = None
        self.original_execute = None
        self.captured_handlers = []

    def initialization(self):
        """Инициализация плагина"""
        self.logger.info("System Console Monitor plugin initialized")
        # self.start_console_monitoring()

    def start_console_monitoring(self):
        """Запуск максимального мониторинга консоли"""
        if not self.is_monitoring:
            self.is_monitoring = True

            # 1. Базовый перехват sys.stdout/stderr
            self.setup_stream_capture()

            # 2. Monkey patch os.write (кроссплатформенный)
            self.setup_os_write_patch()

            # 3. Глобальный patch StreamHandler.emit (самый эффективный)
            # self.setup_global_streamhandler_patch()

            # 4. Перехват execute_and_capture_output
            self.setup_execute_capture()

            # 5. Перехват всех активных логгеров
            self.setup_all_loggers_capture()

            self.send_console_update("Maximum coverage console monitoring started")

    def setup_stream_capture(self):
        """Перехват Python потоков"""
        # Сохраняем оригинальные потоки
        self.original_stdout = sys.stdout
        self.original_stderr = sys.stderr

        # Создаем перехватчики
        self.stdout_capture = ConsoleStreamCapture(
            self.original_stdout,
            lambda msg: self.send_console_update(f"[STDOUT] {msg}"),
        )
        self.stderr_capture = ConsoleStreamCapture(
            self.original_stderr,
            lambda msg: self.send_console_update(f"[STDERR] {msg}"),
        )

        # Заменяем системные потоки
        sys.stdout = self.stdout_capture
        sys.stderr = self.stderr_capture

    def setup_os_write_patch(self):
        """Кроссплатформенный monkey patch для os.write"""
        # Сохраняем оригинальную функцию
        self.original_write = os.write

        def patched_write(fd, data):
            # Вызываем оригинальную функцию
            result = self.original_write(fd, data)

            # Перехватываем запись в stdout/stderr на всех платформах
            if fd in (1, 2):  # stdout=1, stderr=2
                try:
                    text = data.decode("utf-8", errors="ignore")
                    stream_name = "STDOUT" if fd == 1 else "STDERR"

                    for line in text.splitlines():
                        if line.strip():
                            self.send_console_update(
                                f"[OS-{stream_name}] {line.strip()}"
                            )

                except Exception:
                    pass  # Избегаем ошибок декодирования

            return result

        # Заменяем функцию глобально
        os.write = patched_write

    def setup_global_streamhandler_patch(self):
        """Глобальный monkey patch для всех StreamHandler"""
        # Сохраняем оригинальный метод
        self.original_emit = logging.StreamHandler.emit

        def patched_emit(handler_self, record):
            try:
                # Вызываем оригинальный метод
                result = self.original_emit(handler_self, record)

                # Перехватываем только консольные обработчики
                if isinstance(handler_self, logging.StreamHandler) and not isinstance(
                    handler_self, logging.FileHandler
                ):

                    msg = handler_self.format(record)
                    self.send_console_update(f"[{record.name}] {msg}")

                return result
            except Exception:
                pass  # Избегаем рекурсии

        # Заменяем метод глобально для всех StreamHandler
        logging.StreamHandler.emit = patched_emit

    def setup_execute_capture(self):
        """Перехват execute_and_capture_output"""
        try:
            from app.core.lib import execute

            # Сохраняем оригинальную функцию
            self.original_execute = execute.execute_and_capture_output

            def patched_execute(code, variables):
                output, error = self.original_execute(code, variables)

                # Перехватываем вывод
                if output:
                    self.send_console_update(f"[EXECUTE] {output}")

                return output, error

            # Заменяем функцию
            execute.execute_and_capture_output = patched_execute

        except ImportError:
            pass  # Модуль может быть недоступен

    def setup_all_loggers_capture(self):
        """Перехват всех активных логгеров"""
        try:
            # Получаем все логгеры из менеджера
            all_loggers = [
                logging.getLogger(name) for name in logging.root.manager.loggerDict
            ]
            all_loggers.append(logging.getLogger())  # Корневой логгер

            self.captured_handlers = []

            for logger in all_loggers:
                for handler in logger.handlers[:]:
                    if isinstance(handler, logging.StreamHandler) and not isinstance(
                        handler, logging.FileHandler
                    ):
                        # Создаем обертку для обработчика
                        original_emit = handler.emit

                        def wrapped_emit(
                            record, orig=original_emit, logger_name=logger.name
                        ):
                            try:
                                orig(record)
                                msg = handler.format(record)
                                self.send_console_update(
                                    f"{msg}"
                                )
                            except Exception:
                                pass

                        handler.emit = wrapped_emit
                        self.captured_handlers.append((handler, original_emit))

        except Exception as e:
            self.send_console_update(f"Logger capture setup error: {e}")

    def stop_console_monitoring(self):
        """Полная остановка мониторинга с восстановлением всех патчей"""
        if self.is_monitoring:
            self.is_monitoring = False

            # Восстанавливаем потоки
            if self.original_stdout:
                sys.stdout = self.original_stdout
            if self.original_stderr:
                sys.stderr = self.original_stderr

            # Восстанавливаем os.write
            if self.original_write:
                os.write = self.original_write

            # Восстанавливаем StreamHandler.emit
            if self.original_emit:
                logging.StreamHandler.emit = self.original_emit

            # Восстанавливаем execute_and_capture_output
            if self.original_execute:
                try:
                    from app.core.lib import execute

                    execute.execute_and_capture_output = self.original_execute
                except ImportError:
                    pass

            # Восстанавливаем обработчики логгеров
            for handler, original_emit in self.captured_handlers:
                handler.emit = original_emit
            self.captured_handlers = []

            self.send_console_update("Console monitoring stopped")

    def send_console_update(self, message):
        """Отправка обновления консоли"""
        with self.buffer_lock:
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            entry = {"timestamp": timestamp, "text": message}
            self.output_buffer.append(entry)

            # Ограничиваем размер буфера
            if len(self.output_buffer) > self.max_buffer_size:
                self.output_buffer.pop(0)

            # Отправляем через WebSocket
            if self.is_send_data:
                self.sendDataToWebsocket("console_output", entry)

    def cyclic_task(self):
        """Циклическая задача"""
        # Проверяем состояние мониторинга
        if not self.is_monitoring:
            self.start_console_monitoring()

        time.sleep(2)  # Пауза между циклами

    def admin(self, request):
        """Административная страница плагина"""
        with self.buffer_lock:
            recent_output = self.output_buffer[-100:]  # Последние 100 записей

        return self.render(
            "console_monitor.html",
            {
                "plugin_name": self.name,
                "plugin_title": self.title,
                "output_data": recent_output,
                "is_monitoring": self.is_send_data,
            },
        )

    def route_toggle_monitoring(self):
        """Маршрут для переключения мониторинга"""

        @self.blueprint.route("/admin/" + self.name + "/toggle", methods=["POST"])
        def toggle_monitoring():
            self.is_send_data = not self.is_send_data
            return {"status": "ok", "monitoring": self.is_send_data}
