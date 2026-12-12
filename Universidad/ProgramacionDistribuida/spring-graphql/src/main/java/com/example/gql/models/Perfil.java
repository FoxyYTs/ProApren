package com.example.gql.models;

import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

@Document
public record Perfil(@Id String id, String name, String last_name, int billetera) {
}
