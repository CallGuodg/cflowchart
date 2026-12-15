<h1 align="center">cflowchart</h1>

<p align="center">
  <strong>Convierte el código fuente de una función C directamente en un diagrama de flujo ISO 5807 estándar.</strong>
  <br />
  <em>Sin necesidad de compilar, sin cabeceras, sin definiciones de macros — suelta un archivo <code>.c</code> y obtén el diagrama.</em>
</p>

<p align="center">
  <a href="https://github.com/CallGuodg/cflowchart/releases"><img src="https://img.shields.io/badge/release-v0.7.1-2ea44f" alt="release v0.7.1" /></a>
  <a href="#-desarrollo-y-releases"><img src="https://img.shields.io/badge/tests-162%20passing-brightgreen" alt="162 tests passing" /></a>
  <img src="https://img.shields.io/badge/python-3.9+-3776ab" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/C-tree--sitter-orange" alt="C / tree-sitter" />
</p>

<p align="center">
  <a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja-JP.md">日本語</a> | <a href="README.ko-KR.md">한국어</a> | <a href="README.es-ES.md">Español</a> | <a href="README.tr-TR.md">Türkçe</a> | <a href="README.ru-RU.md">Русский</a> | <a href="README.vi-VN.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="../docs/images/web_ui.png" alt="Editor en vivo de cflowchart: código C a la izquierda, diagrama de flujo a la derecha, tabla de variables de interfaz abajo" width="880" />
</p>

---

**Heredas un firmware de cargador de 20 000 líneas, con la lógica de protección enterrada entre capas de `if` y un mar de `goto cleanup` — ¿por dónde empiezas a leer?**

cflowchart nace para firmware embebido como fuentes de alimentación automotrices, cargadores y control de motores: C como lenguaje principal, flujo de control complejo y uso intensivo de `goto cleanup` y máquinas de estados con `switch`. Usa tree-sitter para un **análisis sintáctico tolerante a errores**: solo lee la estructura de las sentencias y no hace análisis semántico; el código con extensiones del compilador se analiza igual, las macros sin definir no afectan y los errores de sintaxis se omiten localmente mientras el resto se sigue dibujando.

```bash
cflowchart obc_control.c -f run_protection_check -F svg -o out/protection.svg
```

> **El objetivo no es un diagrama que solo parezca complejo — es uno que muestre de un vistazo cómo fluyen las ramas, de dónde vienen las variables y si una edición cambió el flujo de control.**

<p align="center"><sub>
<a href="#-funciones">Funciones</a> · <a href="#-en-acción">En acción</a> · <a href="#-inicio-rápido">Inicio rápido</a> · <a href="#-editor-en-vivo-código-y-diagrama-sincronizados">Editor en vivo</a> · <a href="#-comparar-dos-versiones-diff">Diff de flujo</a> · <a href="#-cli-y-python-api">CLI y API de Python</a> · <a href="#-arquitectura">Arquitectura</a> · <a href="#-limitaciones-conocidas">Limitaciones</a> · <a href="#-hoja-de-ruta">Hoja de ruta</a>
</sub></p>

---

## ✨ Funciones

> [!TIP]
> ¿Solo quieres ver cómo se ve? Ve a [En acción](#-en-acción); ¿listo para probarlo? Ve directo a [Inicio rápido](#-inicio-rápido).

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧭 Análisis tolerante, sin compilar</h3>
      <p>tree-sitter solo lee la estructura: <code>__interrupt</code>, <code>#pragma CODE_SECTION</code>, <code>__attribute__</code>, macros sin definir y sintaxis a medio escribir siguen produciendo un diagrama sin hacer fallar la función entera.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🖥 Edición en vivo, código y diagrama sincronizados</h3>
      <p>Escribe código a la izquierda y obtén el diagrama a la derecha; se recalcula 260 ms después de dejar de teclear. Haz clic en cualquier nodo para saltar a su línea de código. Si la sintaxis está incompleta, se conserva el último diagrama bueno.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧮 Tabla de variables de interfaz</h3>
      <p>Lista parámetros, variables de ámbito de archivo y valor de retorno, etiquetando cada uno como entrada / salida / entrada-salida; el código y el diagrama se colorean juntos. La clasificación se rige por tres tablas de reglas, y el tipo y la dirección se pueden editar a mano.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Shift+F8: seguir una variable</h3>
      <p>Pon el cursor en una variable y pulsa: todas sus apariciones en el código reciben un anillo ámbar; los nodos del diagrama que la mencionan conservan su color con borde ámbar y el resto se atenúa. Esc sale.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔀 Diff de flujo de control, no solo qué línea cambió</h3>
      <p>Tras alinear las sentencias compara las aristas salientes de cada punto de decisión y distingue si la edición solo cambió un umbral o si de verdad cambió la estructura de protección; <code>--fail-on flow</code> sirve como puerta de PR.</p>
    </td>
    <td width="50%" valign="top">
      <h3>📦 Tres formas de entrega</h3>
      <p>exe portátil para Windows con lanzador, despliegue con Docker / wheel y HTML de archivo único (con Mermaid incrustado para ver sin conexión). Todo local: tu código no sale de la máquina.</p>
    </td>
  </tr>
</table>

---

## 🧭 En acción

**Manejo unificado de errores con goto** — el patrón de protección más común en código embebido: tres `goto` convergen en la etiqueta `shutdown`:

<details>
<summary>Expandir diagrama (imagen larga)</summary>

![goto cleanup](../docs/images/example_goto.png)

</details>

**Máquina de estados con switch** — incluye el fallthrough desde un `case` vacío:

![switch state machine](../docs/images/example_switch.png)

**Bucle de reintento do-while** — con salida anticipada por `break`:

<details>
<summary>Expandir diagrama (imagen larga)</summary>

![do-while retry](../docs/images/example_do_while.png)

</details>

**Regulador PI con if/else-if anidados**:

<details>
<summary>Expandir diagrama (imagen larga)</summary>

![PI regulator](../docs/images/example_pi_loop.png)

</details>

---

## 🚀 Inicio rápido

### 1. Obtenerlo: tres formas

| Qué quieres hacer | Usa esto | Requisitos |
|---|---|---|
| Usarlo en tu propio PC, doble clic y listo | `cflowchart-0.7.1-win64.zip` | Windows 10/11 x64; el exe no necesita dependencias, `start-web.bat` necesita Python 3.10+ |
| Desplegar en un servidor o compartir en la LAN | `cflowchart-0.7.1-web.zip` | Docker, o Python 3.9+ |
| Solo enviar un diagrama a alguien | HTML de archivo único generado con `-F html --inline-mermaid` | Solo un navegador |

Todo está en la página de [Releases](https://github.com/CallGuodg/cflowchart/releases), junto con `SHA256SUMS.txt`:

```bash
sha256sum -c SHA256SUMS.txt
```

### 2. Paquete de Windows (exe + lanzador)

Al descomprimir obtienes una carpeta con dos puntos de entrada; elige cualquiera:

| Punto de entrada | Qué inicia | Dependencias | ¿Lo bloquea la política de seguridad? |
|---|---|---|---|
| `cflowchart.exe` | Servidor local + navegador | Ninguna (incluye Python) | **Sí**, ver abajo |
| `start-web.bat` | Lo mismo, mismos argumentos e interfaz | Python 3.10+ | No |

Si no sabes cuál elegir, haz doble clic en `start-web.bat`. Busca en orden el paquete de la misma versión ya instalado en el Python actual, un wheel en la misma carpeta y un árbol de fuentes al lado, y luego ejecuta `python -m cflowchart.cli serve`.

El exe incluye su propio intérprete, útil en máquinas sin Python. El uso por línea de comandos está en la misma carpeta:

```bat
cflowchart.exe motor.c -f ctrl_loop -F mermaid
cflowchart.exe motor.c -f isr -F html --inline-mermaid -o isr.html
cflowchart.exe diff old.c new.c
```

La primera vez ejecuta la autocomprobación; te dice si funcionan las tres cosas que pueden fallar — recursos de la interfaz incluidos, analizador de C y Graphviz:

```bat
cflowchart.exe doctor
```

```text
cflowchart   0.7.1
python       3.13.14  (frozen bundle)
platform     win32
web assets   ok  (C:\Users\you\AppData\Local\Temp\_MEIxxxx\cflowchart\web_assets, mermaid 3.2 MB)
parser       ok  (tree-sitter 0.23.2, tree-sitter-c 0.23.4; 6 nodes from a one-line function)
graphviz     not found  -- only -F svg needs it; -F mermaid, -F html and `serve` work without it
```

El exe es un solo archivo, no instala nada y no escribe en el registro: borrar el archivo es desinstalarlo.

> [!WARNING]
> **Al hacer doble clic en el exe aparece «El control de aplicaciones inteligentes bloqueó una aplicación que podría no ser segura»**
>
> Esa máquina tiene Windows 11 Smart App Control activado en modo de cumplimiento. A nivel de
> kernel solo permite ejecutables firmados *y* con reputación de Microsoft; **cualquier cosa sin
> firmar se bloquea, incluso algo compilado hace un momento en la propia máquina**. No hay lista
> de permitidos ni exclusiones. Cambiar el nombre, mover la carpeta, añadir una exclusión de
> antivirus, «Desbloquear» en Propiedades y Ejecutar como administrador no sirven de nada.
>
> Solución: usa `start-web.bat` o instala el wheel con `pip install`. Mismo código, misma
> interfaz web, mismos argumentos; simplemente se carga a través de `python.exe` (firmado) y no
> le afecta esa política. Desactivar Smart App Control también funciona, pero **una vez
> desactivado solo se puede volver a activar reinstalando Windows**, y en equipos de empresa
> normalmente no está permitido; no vale la pena tocarlo por una herramienta interna.

### 3. Desplegar la interfaz web

```bash
unzip cflowchart-0.7.1-web.zip && cd cflowchart-0.7.1-web
docker compose up -d --build
```

Abre `http://<dirección-del-servidor>:8765/`. El paquete incluye un wheel independiente de la plataforma; en máquinas sin Docker directamente:

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

Para compartir en la LAN, servicio systemd, proxy inverso Nginx y límites de seguridad, consulta `DEPLOY.md` dentro del paquete.

### 4. Instalación con pip (cualquier plataforma)

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
python -m cflowchart.cli doctor
```

### 5. Desde el código fuente

```bash
git clone https://github.com/CallGuodg/cflowchart
cd cflowchart
pip install -e .
```

Si tras instalar aparece «cflowchart: orden no encontrada», el directorio `Scripts` de Python no está en PATH:

```bash
# Opción 1: invocar como módulo — siempre funciona
python -m cflowchart.cli motor.c -f ctrl_loop -F svg

# Opción 2: añadir el directorio Scripts a PATH (en Windows, algo como)
# %LOCALAPPDATA%\Programs\Python\Python313\Scripts
```

### 6. La salida SVG necesita Graphviz

`-F dot`, `-F mermaid`, `-F html` y `serve` no lo necesitan; solo `-F svg` rasteriza DOT a través de él:

```bash
winget install --id Graphviz.Graphviz -e     # Windows
brew install graphviz                        # macOS
sudo apt install graphviz                    # Debian/Ubuntu
```

Si está instalado en la ubicación por defecto pero no marcaste «Añadir al PATH», aun así lo encuentra: cflowchart busca en `%ProgramFiles%\Graphviz\bin`, `%LOCALAPPDATA%\Programs\Graphviz\bin`, `/opt/homebrew/bin` y `/usr/local/bin`.

> [!NOTE]
> **Versiones de dependencias fijadas**: `tree-sitter==0.23.2` + `tree-sitter-c==0.23.4`.
> Los wheels posteriores a 0.25 incluyen una extensión nativa sin firmar que, en máquinas Windows
> con políticas de integridad de código (WDAC), falla con
> `DLL load failed ... 应用程序控制策略已阻止该文件` («bloqueado por la política de control de aplicaciones»).
> La causa y las notas de diagnóstico están en [docs/limitations.md](../docs/limitations.md).

---

## 🖥 Editor en vivo: código y diagrama sincronizados

```bash
python -m cflowchart.cli serve      # abre http://127.0.0.1:8765/ automáticamente
cflowchart serve -p 8800 --no-browser
```

Escribe código a la izquierda y obtén el diagrama a la derecha: **cambia un carácter y el diagrama sigue** (se recalcula 260 ms después de dejar de teclear).

- **Pegar y listo**: puedes pegar una función completa o solo su cuerpo (se envuelve automáticamente en una función sintética)
- **Cambio de función**: el desplegable de arriba a la derecha lista todas las funciones del archivo
- **Clic en un nodo para ir al código**: al hacer clic en cualquier nodo, el editor va a las líneas correspondientes y las selecciona (fruto directo de guardar números de línea en el IR)
- **Sintaxis incompleta y no se rompe**: si falla el análisis se conserva el último diagrama bueno y la barra de estado muestra el error; al seguir escribiendo se recupera solo
- **Funciona sin conexión**: Mermaid lo sirve el servidor local, sin red externa
- **Totalmente local**: escucha solo en `127.0.0.1`; el código no se sube ni se guarda en disco y sobrevive a la recarga mediante localStorage
- **Dos modos de refresco**: `Automático` sigue la escritura; `Manual` espera a que pulses refrescar y dibuja el diff sobre el diagrama (siguiente sección)
- **Tabla de variables de interfaz**: debajo de la función se listan todas las variables que cruzan la frontera — parámetros, variables de ámbito de archivo / externas y valor de retorno — con su dirección y tipo, coloreadas en sincronía con el código y el diagrama (ver abajo)
- **La tabla y el diagrama son editables**: tipo y dirección son desplegables; el cambio se propaga al instante al resaltado y al diagrama (guardado localmente, sigue ahí la próxima vez)
- **`Shift+F8` sigue una variable**: pon el cursor en una variable y pulsa; el código y el diagrama la marcan a la vez

### Variables de interfaz: qué entra y qué sale

La tabla bajo la función responde a una pregunta concreta: **qué cambia realmente esta función que el llamador pueda ver**.

Mirar solo los parámetros no basta. En código de control muchas interfaces son estado de ámbito de archivo (`g_duty`, `g_fault`, búferes CAN); una tarea de veinte líneas sin parámetros igualmente lee tres globales y escribe dos. Por eso hay dos criterios:

1. **¿El nombre está definido dentro de esta función?** Si no (los parámetros también cuentan como «no», pero se clasifican aparte), puede ser una interfaz;
2. **¿El cuerpo lo lee o lo escribe?** Eso decide la dirección, no si resulta ser un puntero.

| Forma en el código | Clasificación | Motivo |
| --- | --- | --- |
| `*out = x` / `p->f = x` / `buf[i] = x` | salida | Solo se puede asignar así a través de un puntero; escribe la memoria del llamador |
| `*acc += 1` / `(*p)++` | entrada-salida | Lee antes de escribir, así que es entrada y salida |
| `p = q` / `c.f = x` (parámetro) | no toca al llamador | Modifica una copia local, se indica en la columna de notas |
| `g.f = x` (variable de ámbito de archivo) | salida | Estado compartido que otras funciones pueden leer |
| Solo aparece a la derecha o en condiciones | entrada | |
| No aparece nunca | no usada | Suele ser un parámetro que quedó tras refactorizar |

La columna «Origen» distingue tres casos: `parámetro`, `archivo` (su declaración está en este código, así que se rellena también el tipo) y `externo` (la declaración está en otro sitio; el tipo muestra `—`). El valor de retorno ocupa su propia fila, explicando en la columna de notas de qué líneas y expresión procede.

No se consideran variables de interfaz: nombres de llamadas a funciones, variables locales (incluido `for (int i = ...)`), nombres de miembros de estructuras, etiquetas, constantes en mayúsculas y nombres de `#define` (`OCP_LIMIT` es un límite, no una señal). Cuando se pasa la dirección de un puntero a otra función no se adivina la dirección: se anota «dirección pasada a `Adc_Read()`, puede escribirse».

Los colores son coherentes en los tres sitios: en el código, fondo azul claro = entrada, verde claro = salida, fondo azul con subrayado verde = entrada-salida; en el diagrama, los nodos que referencian esas variables usan el mismo relleno y borde; las etiquetas de la tabla usan la misma gama. Haz clic en cualquier fila y el editor salta a la línea donde aparece. El botón «Copiar tabla» de la derecha da texto separado por tabuladores que se pega directamente en Excel; «MD» da una tabla Markdown para documentos o PR.

> [!NOTE]
> Es un juicio sintáctico, no un comprobador de tipos ni un grafo de llamadas: cuando un puntero se
> pasa a **otra función** que escribe a través de él, esa escritura es invisible aquí, así que solo
> se anota el escape de la dirección. Asignar a un miembro de un parámetro `struct` pasado por valor
> cuenta como modificación local, porque el llamador no la ve.

#### ¿Veredicto incorrecto? Cambia una tabla de reglas

Las reglas de clasificación no están repartidas por los `if` — son tres tablas al principio de `src/cflowchart/interface.py`:

| Tabla | Gobierna |
| --- | --- |
| `CANDIDATE_RULES` | Qué nombres no entran nunca en la tabla: parámetros, definiciones locales, macros, constantes en mayúsculas, funciones llamadas |
| `WRITE_FORMS` / `LOCAL_FORMS` | Qué destinos de asignación escriben la memoria del llamador y cuáles solo la copia local |
| `DIRECTION_RULES` | Evidencia → dirección, evaluada de arriba abajo y gana la primera coincidencia; la última fila es el valor por defecto «no usada» |

Añadir una regla = añadir una fila a una tabla. El escáner, la tabla web y el panel «Reglas» de la interfaz leen los mismos objetos, así que la documentación y el comportamiento no pueden divergir. Al pulsar «Reglas» en la interfaz aparecen exactamente esas tres tablas, con su orden de prioridad.

#### Editar el tipo y la dirección

Las tablas de reglas son heurísticas; quien lee el código a menudo lo sabe mejor. Las columnas `Tipo` y `Dirección` son desplegables:

- Dirección: entrada / salida / entrada-salida / no usada, además de «↺ Restaurar inferido (entrada-salida)» para volver al veredicto de la herramienta;
- Tipo: tres grupos de formas habituales — tipos básicos, enteros de ancho fijo, punteros — además de «Personalizado…»;
- Los cambios se guardan por función en localStorage: siguen ahí al seguir escribiendo o recargar; las celdas editadas llevan `●` y la columna de notas dice «dirección fijada a mano (inferida entrada-salida)», así no se pierde el veredicto original;
- Cambiar la dirección vuelve a renderizar con `overrides` en la petición — el resaltado del código y los rellenos del diagrama cambian juntos, así que nunca ves la tabla diciendo «entrada» mientras el diagrama sigue verde;
- El tipo es solo una etiqueta para personas y exportaciones; no participa en el análisis;
- La fila `return` no es editable: su dirección la fija la firma de la función.

#### Shift+F8: seguir una variable

Pon el cursor en una variable y pulsa `Shift+F8` (o haz clic en «⌖ Resaltar» arriba a la derecha del código): todas las apariciones de ese nombre reciben un anillo ámbar; los nodos del diagrama que la mencionan conservan su color y reciben un borde ámbar, y el resto se atenúa; la cabecera muestra `g_duty · código 4 · diagrama 4 · Esc`. Pulsa otra vez o `Esc` para quitar. La coincidencia es por palabra completa (`out` no ilumina `outer`) y solo dentro de la función actual; si la aparición resaltada queda fuera de pantalla, se desplaza hasta ella automáticamente.

### Tras editar, pulsa Actualizar para ver el diff

El uso real rara vez consiste en «mirar el diagrama mientras escribes»; más bien editas una versión y luego compruebas **si esta vez se movieron las ramas**. Por eso la interfaz tiene dos modos:

| Modo | Comportamiento |
|---|---|
| Automático (por defecto) | Recalcula 260 ms después de dejar de teclear; el diagrama siempre es el código actual |
| Manual | No recalcula solo; pulsa `⟳ Actualizar` (o `Ctrl+Enter`) tras editar para redibujar y **dibujar el diff frente a la línea base sobre este diagrama** |

![web diff](../docs/images/web_diff.png)

- Verde = sentencia añadida, ámbar = texto de sentencia cambiado, recuadro rojo discontinuo = sentencia que estaba en la línea base y ahora se ha borrado
  (las sentencias borradas no tienen posición en el diagrama nuevo, así que se sitúan en una zona discontinua con título en lugar de desaparecer sin más)
- La barra inferior da recuentos y un veredicto: «flujo de control cambiado» / «solo cambió el texto de sentencias» / «coincide con la línea base»
- Haz clic en una insignia de recuento para saltar al nodo correspondiente (con varios del mismo tipo, clics sucesivos rotan); pulsa «Detalles» para una lista por elementos y luego una fila para localizar el nodo y seleccionar su código
- «⚑ Línea base» vuelve a fijar el código actual como punto de partida; si no, la línea base queda en lo que se mostraba al entrar en modo manual, así que el diff se va acumulando
- Antes de refrescar, la cabecera muestra «Sin refrescar» y el diagrama se atenúa entero — mejor mostrar un diagrama viejo con honestidad que fingir que está al día

Por qué no mostrar dos diagramas en paralelo: el paralelo dice «qué es distinto», pero no «¿sigue estando la rama?». Dibujar el diff sobre un solo diagrama ahorra una comparación y obliga a dar un veredicto explícito (¿cambió el flujo de control o no?).

### El HTML de archivo único también funciona sin conexión

```bash
cflowchart motor.c -f isr -F html -o isr.html                    # 3 KB, Mermaid desde CDN
cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html   # 3.3 MB, visible sin red
```

El CDN por defecto mantiene los archivos pequeños; en intranets y máquinas de producción, `--inline-mermaid` incrusta Mermaid para que se abra con doble clic.

---

## 🔀 Comparar dos versiones: diff

La pregunta que de verdad hay que responder en una revisión de código no es «cuántas líneas cambiaron», sino **si cambió la estructura de ramas**. Mover un umbral de 48,0 V a 46,0 V o quitar en silencio una comprobación de protección parece diminuto en un diff de texto, pero no es en absoluto lo mismo.

![control-flow diff](../docs/images/diff.png)

```bash
cflowchart diff examples/protection_v1.c examples/protection_v2.c
```

```
--- examples/protection_v1.c  run_protection  (17 nodes, 2 branches)
+++ examples/protection_v2.c  run_protection  (24 nodes, 4 branches)
summary: +6 -0 ~1 (1 text, 0 branch) | nodes 17 -> 24 | branches 2 -> 4
control flow: CHANGED

  old  new  kind      change
+ -    L20  process   static uint8_t ovp_cnt = 0  [added]
~ L21  L22  decision  vout_mv > 46000  (was: vout_mv > 48000)
+ -    L23  decision  ++ovp_cnt >= 2  [added]
+ -    L28  process   ovp_cnt = 0  [added]
+ -    L31  decision  temp_dc > 900  [added]
```

| Salida | Uso |
|---|---|
| `-F text` (por defecto) | Terminal y registros de CI, un cambio por línea con números de línea antiguo/nuevo |
| `-F html` | Diagramas antes/después en paralelo, nodos coloreados como added / removed / changed |
| `-F mermaid` `-F dot` `-F svg` `-F json` | Pegar en comentarios de PR, alimentar otras herramientas |

```bash
# Código de salida 1 solo si cambió la estructura de ramas; los cambios de umbral pasan
cflowchart diff old.c new.c --fail-on flow

# Código de salida 1 ante cualquier diferencia
cflowchart diff old.c new.c --fail-on change

# Combinar con git (sacar la versión antigua del historial)
git show HEAD~1:motor.c > /tmp/old.c && cflowchart diff /tmp/old.c motor.c --fail-on flow
```

### Cómo distinguir "cambio de texto" de "cambio de estructura"

Dos pasos, ambos sobre el CFG:

1. **Primero alinea por texto de sentencia** (LCS). Así, que las líneas se desplacen, se añadan o quiten comentarios o se inserten filas en otro sitio no rompe la correspondencia.
2. **Luego compara las aristas salientes de cada punto de decisión** (destinos T / F / case). En sentencias con un solo sucesor no se compara «cuál es la siguiente sentencia», porque eso solo indica que se insertó una línea cerca, no que cambió el flujo de control — es la principal fuente de falsos positivos y la parte más difícil de acertar.

Solo hay cuatro tipos: `+` añadida, `-` eliminada, `~` texto cambiado, `~` destino de rama cambiado. La última línea da el veredicto: `control flow: CHANGED` o `unchanged`.

Algo fácil de equivocar: **sustituir una condición por otra** y **cambiar el umbral de la misma condición** producen exactamente la misma forma de grafo; solo difieren en el texto de la condición, así que la similitud las separa:

| Cambio | Similitud | Clasificado como |
|---|---|---|
| `vout > 48.0f` → `vout > 46.0f` | 0.92 | Misma sentencia con otro umbral: cambio de texto, no estructural (`--fail-on flow` pasa) |
| `ilimit > 30.0f` → `vout > 52.0f` | 0.54 | Una rama eliminada + una añadida: cambio estructural |

El umbral está en 0.7: las condiciones cortas comparten demasiada sintaxis (`> `, `.0f`), así que 0.5 reportaría una condición de protección reemplazada como «cambió un número» — justo el tipo de cambio que esta herramienta nunca debe dejar pasar.

---

## 🚫 Por qué no usar una herramienta existente

| Herramienta | Problema |
|---|---|
| Doxygen + graphviz | Genera grafos de llamadas, no diagramas de flujo dentro de una función |
| cflow | Árbol de llamadas en texto, sin diagrama |
| Herramientas de IA en línea | Diagramas no reproducibles, estructura a menudo errónea y el código sale de tu máquina |
| Enfoques basados en libclang | Exigen que el código compile limpio; `__interrupt` de TI C2000, `#pragma CODE_SECTION` y `__attribute__` de Infineon los hacen fallar por completo |

cflowchart usa tree-sitter para un **análisis tolerante**, tomando solo la estructura de las sentencias y sin análisis semántico:

- Código con extensiones del compilador → se analiza igual
- Macros sin definir → sin efecto
- Errores de sintaxis → se omiten localmente y el resto se sigue dibujando

---

## 🌐 Flujo de control admitido

| Estructura | Estado | Notas |
|---|---|---|
| `if` / `else if` / `else` | ✅ | Con etiquetas de rama T/F |
| `for` | ✅ | Inicialización, condición e incremento separados |
| `while` | ✅ | Arista de retorno correcta |
| `do-while` | ✅ | Condición después del cuerpo del bucle |
| `switch` / `case` / `default` | ✅ | **Incluye fallthrough desde un case vacío** |
| `break` / `continue` | ✅ | Vinculados correctamente al bucle o switch más cercano |
| `goto` / etiquetas | ✅ | Saltos hacia delante y hacia atrás, varios goto convergiendo |
| `return` | ✅ | Varios return comparten una salida |
| Combinaciones anidadas | ✅ | Un `break` dentro de un `switch` no se enlaza a un bucle externo |
| Comentarios | ✅ | Ignorados automáticamente, sin nodos |
| Bloques de sentencias sueltos | ✅ | Pegar solo el cuerpo de la función funciona |
| Palabras clave de extensión del compilador | ✅ | Se omiten de forma tolerante |

---

## 🎛 CLI y Python API

### Línea de comandos

```bash
# Listar todas las funciones del archivo
cflowchart motor.c -l

# Por defecto: DOT a stdout
cflowchart motor.c

# Elegir función y generar SVG
cflowchart motor.c -f ctrl_loop -F svg -o ctrl.svg

# Página web interactiva de archivo único (Mermaid desde CDN, 3 KB)
cflowchart motor.c -f isr_adc -F html -o isr.html

# Intranet / máquina de producción: incrustar Mermaid en el HTML para ver sin red
cflowchart motor.c -f isr_adc -F html --inline-mermaid -o isr.html

# Abrir el editor en vivo
cflowchart serve

# Generar en lote todas las funciones del archivo
cflowchart motor.c -a -F svg -o out/

# Analizar directamente un fragmento pegado
cflowchart - -F mermaid < snippet.c

# Autocomprobación estructural: nodos huérfanos, salidas ausentes, etc.
cflowchart motor.c -f ctrl_loop --check --stats

# Autocomprobación tras instalar: recursos, analizador, Graphviz
python -m cflowchart.cli doctor

# Comparar dos versiones: ¿cambió la estructura de ramas?
cflowchart diff v1/ctrl.c v2/ctrl.c
cflowchart diff v1/ctrl.c v2/ctrl.c -F html -o diff.html
```

| Opción | Significado |
|---|---|
| `-f, --function` | Nombre de la función objetivo |
| `-i, --index` | Seleccionar función por índice, por defecto 0 |
| `-l, --list` | Listar todas las definiciones de función |
| `-a, --all` | Renderizar todas las funciones en lote (requiere `-o`) |
| `-F, --format` | `dot` / `svg` / `mermaid` / `html` / `json` |
| `-o, --output` | Archivo o directorio de salida |
| `--check` | Informar de problemas estructurales del diagrama |
| `--stats` | Imprimir estadísticas de nodos y ramas |
| `--wrap` | Ancho de ajuste de etiquetas |
| `--splines` | Estilo de trazado de aristas, por defecto `polyline` |
| `--inline-mermaid` | Con `-F html`, incrustar Mermaid en la página (sin conexión, unos 3.3 MB) |
| `serve` | Subcomando: iniciar el editor en vivo (`-p` puerto / `--host` / `--no-browser`) |
| `diff` | Subcomando: comparar el flujo de control de dos versiones (ver sección anterior) |

### Python API

```python
from cflowchart import flowchart, render_dot, render_svg

cfg = flowchart(open("motor.c").read(), function="ctrl_loop")

print(cfg.statistics())
# {'nodes': 28, 'edges': 32, 'decisions': 6, 'loop': 2, ...}

# Cada nodo lleva su número de línea, para poder volver a él
for node in cfg.nodes:
    print(node.start_line, node.kind.value, node.label)

open("ctrl.dot", "w").write(render_dot(cfg))
```

---

## 🧠 Decisiones de diseño

Son decisiones deliberadas, no trabajo sin terminar:

**1. Las macros no se expanden.**
`duty = MAX(a, b);` es en el diagrama una sola caja de proceso «llamar a MAX», no un ternario expandido.
Motivo: al revisar un lazo de control, la granularidad útil para un ingeniero es «llamó a MAX»; expandirlo empeora la lectura.

**2. La evaluación en cortocircuito no se divide.**
`if (a && b && c)` se dibuja como un rombo con la condición completa, no como tres rombos anidados.
Un CFG estricto lo dividiría en tres nodos de decisión, pero ese diagrama sería ilegible.

**3. `break` / `continue` no tienen nodo propio.**
Se conectan directamente desde la arista de la rama al punto de convergencia (en discontinuo), evitando un montón de cajas que solo dicen `break`.

**4. Un `if` sin `else` recibe un pequeño nodo de convergencia.**
Es necesario para la corrección estructural — la rama falsa necesita dónde caer. Es pequeño y no estorba visualmente.

**5. El trazado por defecto es `polyline`, no `ortho`.**
El trazado ortogonal parece más «de ingeniería», pero en la práctica empuja las etiquetas a zonas vacías y hace que los segmentos atraviesen cajas. Se puede volver con `--splines ortho`.

---

## 🔧 Arquitectura

El activo central es la capa intermedia CFG, no el dibujo. Añadir un nuevo formato de salida (PlantUML, draw.io, Visio XML) solo requiere escribir un renderizador sin tocar el código de análisis; la interfaz web es igual — otro consumidor del CFG. El navegador no analiza nada de C, así que la interfaz nunca puede producir un diagrama distinto del CLI.

```
Fuente C
  │
  ├─ parser.py      análisis con tree-sitter, localiza definiciones de función
  │                   ↓
  ├─ ir.py          modelo de datos CFG (Node / Edge, cada nodo con número de línea)
  │                   ↓
  ├─ cfg.py         construcción AST → CFG por descenso recursivo
  │                   · resolución diferida de break/continue (destino aún no creado)
  │                   · prescansado de destinos goto (soporta saltos hacia delante)
  │                   ↓
  ├─ interface.py   Frontera de la función: qué variables entran y salen (tres tablas de reglas + escaneo sintáctico)
  │                   · CANDIDATE_RULES  qué no cuenta como interfaz
  │                   · WRITE_FORMS      qué asignaciones escriben en el llamador
  │                   · DIRECTION_RULES  evidencia → dirección, dirigido por tablas
  │                   ↓
  ├─ diff.py        Comparación estructural de dos CFG (alineación de sentencias + comparación de aristas)
  │                   ↓
  ├─ render/        dot.py / mermaid.py / diff.py
  │                   ↓
  └─ web.py         Servidor HTTP local: POST /api/render → Mermaid + números de línea de nodo
                    (con baseline: diff.py compara primero y dibuja el diff en el diagrama;
                     con overrides: aplica el cambio de dirección antes de colorear; GET /api/rules da las tablas)
                    web_assets/ frontend (sin framework ni paso de compilación) + Mermaid local incluido
packaging/          Capa de distribución, no participa en tiempo de ejecución
  ├─ cflowchart.spec  Configuración PyInstaller onefile (icono, versión, recogida de recursos)
  ├─ build.py         Construye todos los artefactos de una vez + verifica el contenido del archivo
  ├─ Dockerfile       Imagen de la interfaz web (python:3.12-slim, no root, comprobación de salud)
  └─ DEPLOY.md        Manual de despliegue: Docker / systemd / LAN / límites de seguridad
```

**Análisis estático y presentación están estrictamente separados**: parser / ir / cfg / interface / diff son análisis estático determinista — el mismo código da el mismo diagrama cada vez; los renderizadores y la interfaz web son solo consumidores. El navegador no analiza C, así que la interfaz nunca puede producir un diagrama distinto del CLI.

---

## ⚠ Limitaciones conocidas

- **Las macros no se expanden**, así que el flujo dentro de `#define` es invisible.
- **Las etiquetas `goto` solo se resuelven dentro de la misma función**; entre funciones no se admite (C tampoco lo permite).
- **Un `case` anidado dentro de un `if` dentro de un `switch`** (Duff's device y similares) se degrada a tratamiento normal.
- **Llamadas por puntero a función y ensamblador en línea** se tratan como sentencias normales.
- **Funciones muy grandes** (cientos de nodos) producen diagramas muy anchos; usa `--stats` para ver el tamaño primero.
- Para diagramas complejos, mejor SVG y ampliar en un visor que PNG.
- **Los anchos de panel de la interfaz web no se persisten en el servidor**, solo en localStorage del navegador; cambiar de navegador obliga a arrastrarlos otra vez.
- **La interfaz web dibuja una función cada vez**; usa el desplegable para cambiar o `-a` para generar en lote.
- **La línea base del diff web solo vive en la pestaña actual**: el código se guarda en localStorage, pero la línea base no (puede ser grande) y se pierde al recargar; además va por función y se vacía al cambiarla.
- **diff alinea por texto de sentencia**: una reescritura completa (por ejemplo, otro enfoque de implementación) aparece como «un bloque eliminado + un bloque añadido» en vez de cambios línea a línea — para eso es mejor un diff de texto.
- **«Cambió el destino de una rama» en diff solo se aplica a puntos de decisión reales**: añadir una sentencia a una rama cuenta como «una sentencia añadida», no como «rama cambiada». Es una supresión deliberada de falsos positivos, guiada por si `--fail-on flow` debería bloquear esa fusión.

---

## 🤝 Desarrollo y releases

```bash
pip install -e .
python -m unittest discover -s tests -v
```

162 casos de prueba que cubren cada forma fácil de equivocar y errores reales corregidos durante el desarrollo (pérdida de código tras un `goto`, comentarios tratados como sentencias, etiquetas cortas de Mermaid sin escapar, nodos de círculo vacío, etiquetas de arista de case duplicadas, texto ilegible en tema oscuro, una condición de protección reemplazada tomada por cambio de umbral, `p = q` mal juzgado como parámetro de salida), para evitar regresiones.

El frontend no tiene paso de compilación: edita `web_assets/app.js` o `app.css` y recarga la página; el servidor lee del disco en cada petición.

### Modelo de ramas

Cuatro niveles de rama fluyen en un sentido, con tres reglas:

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──rama──▶  release/*
```

- `feature/*` solo puede fusionarse en `develop`
- `main` solo puede fusionarse desde `develop`
- `release/*` solo puede ramificarse desde `main`

Reglas completas, matriz de verificación, pasos de publicación y cómo convertir la comprobación de la política de ramas en una barrera del servidor están en [`docs/branching.md`](../docs/branching.md). Antes de hacer commit, considera activar el guardián local:

```bash
git config core.hooksPath .githooks
```

### Empaquetado y publicación

```bash
python packaging/build.py          # todo de una vez: exe, wheel, sdist, dos zips, SHA256SUMS
python packaging/build.py --only-exe
python packaging/build.py --skip-exe
```

Lo que hay en `dist/` es exactamente lo que se sube a Releases. Dos cosas que conviene saber:

- **El exe es un PyInstaller onefile**, con spec en `packaging/cflowchart.spec`. El script de compilación desempaqueta el artefacto para confirmar que `web_assets` (incluidos los 3.3 MB de Mermaid) y las dos extensiones de tree-sitter están realmente dentro — si falta una pieza, la compilación igualmente tiene éxito y solo explota cuando un usuario hace clic.
- **La máquina de compilación no necesariamente puede ejecutar el exe que produjo.** Las máquinas con políticas de control de aplicaciones bloquean cualquier exe sin firmar; en ese caso el script genera automáticamente la demo sin conexión en modo módulo, imprime una nota y no falla la compilación.
- El subcomando `doctor` existe para «¿funciona de verdad tras instalar?»: analiza de verdad un fragmento de C y lee de verdad los recursos de la interfaz, en lugar de comprobar si existen archivos.

---

## 🗺 Hoja de ruta

- [ ] Vista combinada de varias funciones (cadena de llamadas + flujo interno)
- [x] Interfaz interactiva: edición enlazada, clic en nodo para ir al código (`cflowchart serve`)
- [ ] Resaltado de ruta (colorear el camino desde la entrada hasta el nodo seleccionado)
- [ ] Extensión de VS Code: clic derecho en una función para generar el diagrama
- [x] Modo `--diff`: comparar el flujo de control de dos versiones de una función (caso de revisión de código)
- [x] Llevar el diff a la interfaz web (`-F html` en paralelo; `serve` superpone el diff tras refrescar en manual)
- [x] Empaquetado y distribución: exe único para Windows, wheel, paquete Docker, GitHub Releases
- [ ] Informe de complejidad ciclomática / profundidad de anidamiento

---

<p align="center">
  <strong>Deja de adivinar el flujo de control leyendo código. Suéltalo y deja que lo dibuje.</strong>
</p>

<p align="center">
  <sub><a href="../LICENSE">MIT License</a> · © Hanson</sub>
</p>
