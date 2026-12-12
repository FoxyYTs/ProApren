package com.example.gql.models;

import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

// Último id numérico usado por colección; Mongo no tiene autoincremento propio
@Document("contadores")
public record Contador(@Id String id, long valor) {
}
