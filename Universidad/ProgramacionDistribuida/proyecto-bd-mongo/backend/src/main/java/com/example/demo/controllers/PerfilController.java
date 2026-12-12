package com.example.demo.controllers;

import com.example.demo.modelo.Perfil;
import com.example.demo.repositories.PerfilRepository;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/index/")
@CrossOrigin(origins = "*", allowedHeaders = "*")
public class PerfilController {

	private final PerfilRepository perfilRepository;

	public PerfilController(PerfilRepository perfilRepository) {
		this.perfilRepository = perfilRepository;
	}

	@GetMapping("/all")
	public List<Perfil> getAll() {
		return perfilRepository.findAll();
	}

	@PostMapping("/perfiles")
	@ResponseStatus(HttpStatus.CREATED)
	public Perfil newPerfil(@Valid @RequestBody Perfil perfil) {
		perfil.setId(null); // el POST solo crea, nunca sobrescribe
		try {
			return perfilRepository.save(perfil);
		} catch (DuplicateKeyException e) {
			throw new ResponseStatusException(HttpStatus.CONFLICT, "docIdentidad ya registrado");
		}
	}

	@DeleteMapping("/perfiles/{id}")
	@ResponseStatus(HttpStatus.NO_CONTENT)
	public void deletePerfil(@PathVariable String id) {
		if (!perfilRepository.existsById(id)) {
			throw new ResponseStatusException(HttpStatus.NOT_FOUND);
		}
		perfilRepository.deleteById(id);
	}
}
