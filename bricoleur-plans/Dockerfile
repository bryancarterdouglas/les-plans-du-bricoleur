# L'appli tient dans cette image : quand Umbrel met à jour, il télécharge la nouvelle image.
# (Umbrel ne recopie pas les dossiers comme www/ lors d'une mise à jour.)
FROM python:3.12-alpine
WORKDIR /app
COPY server.py /app/server.py
COPY www /app/www
EXPOSE 8088
CMD ["python", "server.py"]
