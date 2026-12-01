export interface Palabra {
  competencia: string;
  palabra: string;
  significado: string;
}

export interface Competencia {
  competencia: string;
  palabras: Palabra[];
}
