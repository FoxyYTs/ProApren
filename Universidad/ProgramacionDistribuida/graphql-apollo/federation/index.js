// Levanta los dos subgrafos y luego el gateway, que los necesita arriba para componer el esquema.
await import("./estudiantes.js");
await import("./notas.js");
await import("./gateway.js");
