# Proyecto base de datos — MongoDB + Spring Boot + Vue

Basado en la guía `5 Proyecto bases de datos.pdf` (Act. 1 Back-End y Act. 3 Front End), con Mongo local en vez de Atlas.

```bash
docker compose up -d --build   # http://localhost:8081
docker compose down            # agrega -v para borrar los datos
```

API (detrás de nginx en `/index/`): `GET /index/all`, `POST /index/perfiles`, `DELETE /index/perfiles/{id}`.

Desarrollo sin Docker: `docker compose up -d mongo` (exponiendo 27017), `cd backend && mvn spring-boot:run`, `cd frontend && npm install && npm run dev`.
