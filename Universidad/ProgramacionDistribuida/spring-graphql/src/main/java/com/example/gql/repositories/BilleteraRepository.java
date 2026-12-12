package com.example.gql.repositories;

import com.example.gql.models.Billetera;
import org.springframework.data.mongodb.repository.MongoRepository;

public interface BilleteraRepository extends MongoRepository<Billetera, Integer> {
}
