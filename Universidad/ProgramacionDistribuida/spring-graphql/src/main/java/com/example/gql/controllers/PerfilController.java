package com.example.gql.controllers;

import com.example.gql.models.Billetera;
import com.example.gql.models.Contador;
import com.example.gql.models.Perfil;
import com.example.gql.repositories.BilleteraRepository;
import com.example.gql.repositories.PerfilRepository;
import java.util.List;
import org.springframework.data.mongodb.core.FindAndModifyOptions;
import org.springframework.data.mongodb.core.MongoOperations;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.Update;
import org.springframework.graphql.data.method.annotation.Argument;
import org.springframework.graphql.data.method.annotation.MutationMapping;
import org.springframework.graphql.data.method.annotation.QueryMapping;
import org.springframework.graphql.data.method.annotation.SchemaMapping;
import org.springframework.stereotype.Controller;

@Controller
public class PerfilController {

	private final PerfilRepository perfilRepository;
	private final BilleteraRepository billeteraRepository;
	private final MongoOperations mongo;

	public PerfilController(PerfilRepository perfilRepository, BilleteraRepository billeteraRepository,
			MongoOperations mongo) {
		this.perfilRepository = perfilRepository;
		this.billeteraRepository = billeteraRepository;
		this.mongo = mongo;
	}

	@QueryMapping
	public Perfil perfilById(@Argument String id) {
		return perfilRepository.findById(id).orElse(null);
	}

	@QueryMapping
	public List<Perfil> perfiles() {
		return perfilRepository.findAll();
	}

	@MutationMapping
	public Perfil crearPerfil(@Argument String name, @Argument String last_name, @Argument int billetera) {
		// insert y no save: si el id ya existiera, falla en vez de sobrescribir ese perfil
		return perfilRepository.insert(new Perfil(siguienteId(), name, last_name, billetera));
	}

	// $inc atómico en Mongo: dos creaciones simultáneas nunca reciben el mismo número
	private String siguienteId() {
		Contador contador = mongo.findAndModify(
				Query.query(Criteria.where("_id").is("perfiles")),
				new Update().inc("valor", 1),
				FindAndModifyOptions.options().returnNew(true).upsert(true),
				Contador.class);
		return String.valueOf(contador.valor());
	}

	// Solo cambia los campos que llegan; null si el perfil no existe
	@MutationMapping
	public Perfil actualizarPerfil(@Argument String id, @Argument String name,
			@Argument String last_name, @Argument Integer billetera) {
		return perfilRepository.findById(id)
				.map(p -> perfilRepository.save(new Perfil(p.id(),
						name != null ? name : p.name(),
						last_name != null ? last_name : p.last_name(),
						billetera != null ? billetera : p.billetera())))
				.orElse(null);
	}

	@MutationMapping
	public boolean eliminarPerfil(@Argument String id) {
		if (!perfilRepository.existsById(id)) {
			return false;
		}
		perfilRepository.deleteById(id);
		return true;
	}

	// Debe llamarse igual que el campo del esquema, o mapearse con @SchemaMapping("billetera")
	@SchemaMapping
	public Billetera billetera(Perfil perfil) {
		return billeteraRepository.findById(perfil.billetera()).orElse(null);
	}
}
