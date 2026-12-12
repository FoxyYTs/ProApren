#include <iostream>
#include <string>
#include <vector>
#include <queue>
#include <map>
#include <fstream>
#include <sstream>
#include <bitset>

//uso
//./main
//y luego elegir una opcion del menu (comprimir, descomprimir o salir)


struct Nodo{
    char caracter;
    int frecuencia;
    Nodo *izquierda;
    Nodo *derecha;
    Nodo (char c, int f, Nodo* izq=nullptr, Nodo* der=nullptr){
        caracter=c;
        frecuencia=f;
        izquierda=izq;
        derecha=der;
    }
};
struct Comparacion{ // se va a encargar de comparar los nodos
    bool operator()(Nodo* a, Nodo* b){
        return a->frecuencia>b->frecuencia;
    }
};
void eliminarArbol(Nodo* raiz){  //eliminando el arbol de forma recursiva
    if (raiz ==nullptr){
        return;
    }else {
        eliminarArbol(raiz->izquierda);
        eliminarArbol(raiz->derecha);
        delete raiz;
    }
}
void generarCodigos(Nodo* raiz, std::string cadena, std::map<char, std::string>& codigosHuffman){ //anotar cual es el recorrido que hice, y nodos con map por los que pase
    if (raiz==nullptr){
        return;
    }
    if (!raiz->izquierda && !raiz->derecha){
        codigosHuffman[raiz->caracter]= cadena;
    }
    generarCodigos(raiz->izquierda, cadena+"0", codigosHuffman);//en codigosHuffman se guardan los codigos que estamos generando
    generarCodigos(raiz->derecha, cadena+"1", codigosHuffman);
}
Nodo* construirArbol(const std::map<char, int>& mapaDeFrecuencias){
    std::priority_queue<Nodo*, std::vector<Nodo*>, Comparacion>cola;  //hacemos la organizacion para saber cual organizamos primero
    for (auto const & par: mapaDeFrecuencias){ //crea un nodo hoja por cada caracter
        cola.push(new Nodo (par.first,par.second)); //la cola usa Comparacion para ordenar
    }
    while (cola.size()>1){ //voy armando la estructura del arbol
        Nodo* izquierda= cola.top();
        cola.pop();
        Nodo* derecha= cola.top();
        cola.pop(); //sacar un objeto de una lista
        int sumaDeFrecuencias= izquierda->frecuencia+derecha->frecuencia;//hace las sumas de las frecuencias
        Nodo* nodoPadre= new Nodo('$',sumaDeFrecuencias,izquierda,derecha); //le paso el valor al nodo padre
        cola.push(nodoPadre);
    }
    return cola.top(); //el ultimo nodo que queda es la raiz
}
//comprime
std::string traduccionABinario(const std::string & texto, const std::map<char, std::string> & codigosHuffman){//funcion que se va a encargar de codificar, juntar el valor en binario de todas las letras
    std::string codigoTraducido= ""; // seria toda la linea pero traducida sin llenar todavia
    for (char c: texto){  //se va llenando con 0 y 1
        codigoTraducido+= codigosHuffman.at(c);
    }
    return codigoTraducido;
}
//funcion que se encarga de traducir de binario a letras
std::string traduccionALetras(const std::string& codigoTraducido, Nodo* raiz){
    if (raiz==nullptr){
        return "";
    }
    std::string otraVezLetras = "";
    Nodo* actual = raiz;
    for (char bit : codigoTraducido) {
        if (bit == '0'){
            actual=actual->izquierda;
        }
        else{
            actual=actual->derecha;
        }
        if(!actual->izquierda && !actual->derecha){
            otraVezLetras+=actual->caracter;
            actual=raiz;
        }
    }
    return otraVezLetras;
}
void escribirArchivoBinario(const std::string & nombreDelArchivo, const std::map<char, std::string>& codigosHuffman, const std::string & codigoTraducido){
    std::ofstream archivo(nombreDelArchivo,std::ios::binary); //estoy creando el archivo
    if(!archivo.is_open()){
        std::cerr<<"Error: No se pudo abrir el archivo para escritura."<<std::endl;
        return;
    }
    for(const auto & par: codigosHuffman){
        archivo<<par.first<<":"<<par.second<<"\n"; //guardamos la tabla de codigos al inicio del archivo
    }
    archivo<<"EOF\n";
    int relleno=(8-(codigoTraducido.length()%8))%8;
    archivo.put(static_cast<unsigned char>(relleno));
    for(size_t i=0; i<codigoTraducido.length();i+=8){
        std::string byteTexto=codigoTraducido.substr(i,8);
        if (byteTexto.length()<8){
            byteTexto.append (8-byteTexto.length(),'0');
        }
        unsigned char byteActual = static_cast<unsigned char>(std::bitset<8>(byteTexto).to_ulong());
        archivo.put(byteActual);
    }

    archivo.close();
}

void leerArchivoBinario(const std::string& nombreDelArchivo, std::string& otraVezLetras, std::map<char, std::string>& codigosHuffman) {
    std::ifstream archivo(nombreDelArchivo, std::ios::binary);
    if (!archivo.is_open()) {
        std::cerr << "Error: No se pudo abrir el archivo para lectura." << std::endl;
        return;
    }

    std::string linea;
    while (std::getline(archivo, linea) && linea != "EOF") {
        size_t posicionDosPuntos = linea.find(':');
        if (posicionDosPuntos != std::string::npos) {
            char caracter = linea[0];
            std::string codigo = linea.substr(posicionDosPuntos + 1);
            codigosHuffman[caracter] = codigo;
        }
    }

    if (archivo.eof()) {
        std::cerr << "Error: No se encontró el marcador de fin de encabezado (EOF)." << std::endl;
        return;
    }

    unsigned char byteRelleno;
    archivo.read(reinterpret_cast<char*>(&byteRelleno), 1);
    int relleno = static_cast<int>(byteRelleno);

    std::string codigoTraducido = "";
    unsigned char byteActual;
    while (archivo.read(reinterpret_cast<char*>(&byteActual), 1)) {
        codigoTraducido += std::bitset<8>(byteActual).to_string();
    }

    archivo.close();

    if (relleno > 0) {
        codigoTraducido.resize(codigoTraducido.length() - relleno);
    }

    Nodo* raiz = new Nodo('$', 0);
    for (const auto& par : codigosHuffman) {
        Nodo* actual = raiz;
        for (char bit : par.second) {
            if (bit == '0') {
                if (!actual->izquierda) {
                    actual->izquierda = new Nodo('$', 0);
                }
                actual = actual->izquierda;
            } else {
                if (!actual->derecha) {
                    actual->derecha = new Nodo('$', 0);
                }
                actual = actual->derecha;
            }
        }
        actual->caracter = par.first;
    }

    otraVezLetras = traduccionALetras(codigoTraducido, raiz);
    eliminarArbol(raiz);
}

//lee el archivo de entrada, lo comprime y guarda el resultado en el archivo de salida
bool comprimirArchivo(const std::string& archivoEntrada, const std::string& archivoSalida){
    std::ifstream entrada(archivoEntrada);
    if (!entrada.is_open()) {
        std::cerr << "Error: No se pudo abrir el archivo de entrada." << std::endl;
        return false;
    }
    std::string texto((std::istreambuf_iterator<char>(entrada)), std::istreambuf_iterator<char>());
    entrada.close();

    if (texto.empty()) {
        std::cerr << "Error: El archivo de entrada esta vacio." << std::endl;
        return false;
    }

    // Contar frecuencias
    std::map<char, int> mapaDeFrecuencias;
    for (char c : texto) {
        mapaDeFrecuencias[c]++;
    }

    Nodo* raiz = construirArbol(mapaDeFrecuencias);
    std::map<char, std::string> codigosHuffman;
    generarCodigos(raiz, "", codigosHuffman);

    std::string codigoTraducido = traduccionABinario(texto, codigosHuffman);
    escribirArchivoBinario(archivoSalida, codigosHuffman, codigoTraducido);

    std::cout << "Compresion exitosa. Archivo guardado como " << archivoSalida << std::endl;

    eliminarArbol(raiz);
    return true;
}

//lee el archivo comprimido, lo descomprime y guarda el texto en el archivo de salida
bool descomprimirArchivo(const std::string& archivoEntrada, const std::string& archivoSalida){
    std::string otraVezLetras;
    std::map<char, std::string> codigosHuffman;
    leerArchivoBinario(archivoEntrada, otraVezLetras, codigosHuffman);

    if (otraVezLetras.empty()) {
        std::cerr << "Error: La decodificación falló. El archivo de salida puede estar vacío." << std::endl;
        return false;
    }
    std::ofstream salida(archivoSalida);
    if (!salida.is_open()) {
        std::cerr << "Error: No se pudo abrir el archivo de salida." << std::endl;
        return false;
    }
    salida << otraVezLetras;
    salida.close();
    std::cout << "Descompresion exitosa. Archivo guardado como " << archivoSalida << std::endl;
    return true;
}

//muestra un mensaje y devuelve la linea que escribe el usuario
std::string pedirTexto(const std::string& mensaje){
    std::string respuesta;
    std::cout << mensaje;
    std::getline(std::cin, respuesta);
    return respuesta;
}

void mostrarMenu(){
    std::cout << "\n===== Compresor de Huffman =====" << std::endl;
    std::cout << "1. Comprimir un archivo" << std::endl;
    std::cout << "2. Descomprimir un archivo" << std::endl;
    std::cout << "3. Salir" << std::endl;
}

int main (){
    std::string opcion;
    while (true){
        mostrarMenu();
        opcion = pedirTexto("Elige una opcion: ");
        if (!std::cin){ //se cerro la entrada (por ejemplo con Ctrl+D)
            std::cout << std::endl;
            break;
        }

        if (opcion == "1"){
            std::string archivoEntrada = pedirTexto("Archivo a comprimir (ej. entrada.txt): ");
            std::string archivoSalida = pedirTexto("Nombre del archivo comprimido (ej. salida.huff): ");
            comprimirArchivo(archivoEntrada, archivoSalida);
        } else if (opcion == "2"){
            std::string archivoEntrada = pedirTexto("Archivo a descomprimir (ej. salida.huff): ");
            std::string archivoSalida = pedirTexto("Nombre del archivo recuperado (ej. recuperado.txt): ");
            descomprimirArchivo(archivoEntrada, archivoSalida);
        } else if (opcion == "3"){
            std::cout << "Hasta luego." << std::endl;
            break;
        } else {
            std::cout << "Opcion invalida. Escribe 1, 2 o 3." << std::endl;
        }
    }

    return 0;
}
