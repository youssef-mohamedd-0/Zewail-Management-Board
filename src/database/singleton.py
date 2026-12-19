import threading


class DatabaseManagerSingleton:
  
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance.db = None
        return cls._instance

    def set_db(self, db):
     
        self.db = db

    def get_session(self):
        if self.db is None:
            raise RuntimeError("Database is not set yet.")
        return self.db.session
