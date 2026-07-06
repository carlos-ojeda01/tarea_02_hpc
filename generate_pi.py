import urllib.request
import time

print("Descargando 100 millones de decimales de Pi desde el MIT por streaming...")
start = time.time()

url = "https://stuff.mit.edu/afs/sipb/contrib/pi/pi-billion.txt"
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})

# Leemos 100M + 2 bytes (para el '3.')
with urllib.request.urlopen(req) as response:
    pi_data = response.read(100000002).decode('ascii')

# Quitamos el '3.' para aislar los decimales
pi_string = pi_data[2:]

with open("pi_100m.txt", "w") as f:
    f.write(pi_string)

print(f"¡Archivo 'pi_100m.txt' listo y guardado en {time.time() - start:.2f} segundos!")