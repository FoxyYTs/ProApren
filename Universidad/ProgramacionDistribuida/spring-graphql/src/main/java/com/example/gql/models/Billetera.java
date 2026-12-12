package com.example.gql.models;

import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

@Document
public record Billetera(@Id int id, int balance) {
}
