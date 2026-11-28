const tren = document.getElementById("tren"); /*para usar las etiquetas*/
const texto = document.getElementById("texto");
const escena = document.getElementById("escena");

let progreso = 0; /*let para que cambie*/
const inicio = -190; /*el lugar de donde sale el tren*/

const intervalo = setInterval(() => {
  progreso++; /*aumenta el progreso*/

  const fin = escena.offsetWidth + 10; /*para que se vaya el tren entero*/
  const x = inicio + ((fin - inicio) * progreso) / 100; /*regla de 3 para localizar el tren*/

  tren.style.transform = `translateX(${x}px)`; /*meter los valores calculados*/
  texto.textContent = `${progreso}%`;

  if (progreso >= 100) { /*para pararlo y cambiar de pestaña*/
    clearInterval(intervalo);
    window.location.href = "prac.html"; /*redirige a la página principal*/
  }
}, 20);
