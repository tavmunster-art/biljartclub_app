import os
import threading


def schedule_server_shutdown():
    def stop():
        os._exit(0)

    threading.Timer(1, stop).start()
