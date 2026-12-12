package com.example.demo.modelo;

import jakarta.validation.constraints.NotBlank;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.index.Indexed;
import org.springframework.data.mongodb.core.mapping.Document;

@Document
public class Perfil {

	// String en vez del int de la guía: Mongo genera el ObjectId solo
	@Id
	private String id;
	@NotBlank
	@Indexed(unique = true)
	private String docIdentidad;
	@NotBlank
	private String nombres;
	@NotBlank
	private String apellidos;

	public Perfil() {
	}

	public Perfil(String docIdentidad, String nombres, String apellidos) {
		this.docIdentidad = docIdentidad;
		this.nombres = nombres;
		this.apellidos = apellidos;
	}

	public String getId() {
		return id;
	}

	public void setId(String id) {
		this.id = id;
	}

	public String getDocIdentidad() {
		return docIdentidad;
	}

	public void setDocIdentidad(String docIdentidad) {
		this.docIdentidad = docIdentidad;
	}

	public String getNombres() {
		return nombres;
	}

	public void setNombres(String nombres) {
		this.nombres = nombres;
	}

	public String getApellidos() {
		return apellidos;
	}

	public void setApellidos(String apellidos) {
		this.apellidos = apellidos;
	}
}
