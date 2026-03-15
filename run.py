import tornado.ioloop
from server import app

PORT = 8522
app.listen(PORT)
print(f"Campus Cafeteria Simulation → http://127.0.0.1:{PORT}")
tornado.ioloop.IOLoop.current().start()
