package com.example.gql;

import com.example.gql.models.Billetera;
import com.example.gql.models.Contador;
import com.example.gql.models.Perfil;
import com.example.gql.repositories.BilleteraRepository;
import com.example.gql.repositories.PerfilRepository;
import java.util.List;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.data.mongodb.core.MongoOperations;

@SpringBootApplication
public class GqlApplication {

	public static void main(String[] args) {
		SpringApplication.run(GqlApplication.class, args);
	}

	// Datos de la guía; solo se insertan la primera vez para no pisar lo creado con mutaciones
	@Bean
	CommandLineRunner datosIniciales(PerfilRepository perfiles, BilleteraRepository billeteras, MongoOperations mongo) {
		return args -> {
			if (perfiles.count() == 0) {
				billeteras.saveAll(List.of(
						new Billetera(1234, 1110),
						new Billetera(4567, 54800),
						new Billetera(7890, 100500)));
				perfiles.saveAll(List.of(
						new Perfil("1", "Effective Java", "jajaj", 1234),
						new Perfil("2", "Hitchhiker", "segundo texto", 4567),
						new Perfil("3", "Down Under", "el ultimo", 7890)));
			}
			// El contador arranca en el mayor id numérico existente para no repetir ninguno
			if (mongo.findById("perfiles", Contador.class) == null) {
				long max = perfiles.findAll().stream()
						.map(Perfil::id)
						.filter(id -> id.matches("\\d+"))
						.mapToLong(Long::parseLong)
						.max().orElse(0);
				mongo.insert(new Contador("perfiles", max));
			}
		};
	}
}
