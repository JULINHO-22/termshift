# Termshift | Planner walkthrough / Guía del simulador

Python 3.11 or newer. Run in this directory. No dependencies, credentials, network or file writes are needed. All courses and academic policies are fictional. The planner runs independently of Knolo.

Python 3.11 o posterior. Ejecuta los comandos en esta carpeta. No se requieren paquetes externos, credenciales ni conexión. El catálogo es ficticio y el simulador funciona sin Knolo.

~~~sh
python -B planner.py
python -B -X utf8 planner.py --lang es
python -B planner.py --cap 4 --defer-field
python -B planner.py --json
python -B -m unittest -v test_planner
~~~

## A question to try / Una pregunta para probar

**If I already have a four-credit limit, will postponing FM cost another year?** Compare the two runs below.

**Si ya tengo un tope de cuatro créditos, ¿aplazar FM me costará otro año?** Compara estos dos casos.

~~~sh
python -B planner.py --cap 4
python -B planner.py --cap 4 --defer-field
~~~

Both finish at T6. At four credits FM, FL and ST cannot all fit in T1, so the first possible AN is already T4. Moving the field pair to T3 changes the path without moving graduation. By contrast, with six credits the same deferral changes the finish from T4 to T6. A three-credit cap makes the required pair impossible.

Ambos terminan en T6. Con cuatro créditos, FM, FL y ST no caben juntos en T1 y la primera oportunidad de tomar AN ya es T4. Mover la pareja de campo a T3 cambia el recorrido sin retrasar el egreso. Con seis créditos, el mismo aplazamiento sí desplaza el final de T4 a T6. Con tres créditos, la pareja obligatoria nunca cabe.

| JSON key | Cap / Tope | FM excluded in T1 / FM excluido en T1 | Earliest graduation / Egreso |
|---|---:|---|---|
| baseline | 6 | No | 4 |
| deferred | 6 | Yes / Sí | 6 |
| cap4 | 4 | No | 6 |
| both | 4 | Yes / Sí | 6 |
| cap3 | 3 | No | null |

Without options, all five cases run. With either planning flag, one case named `custom` runs. A cap is a positive integer and defaults to six. An empty course list is a semester spent waiting. An infeasible case has `feasible: false`, no terms and a null graduation value.

Sin opciones se calculan los cinco casos. Al indicar un límite o aplazamiento se calcula un caso `custom`. El límite admite enteros positivos y por defecto vale seis. Una lista vacía de cursos dentro de un semestre indica espera. Un caso inviable devuelve `feasible: false`, sin semestres y sin fecha de egreso.

## Evidence map / Mapa de evidencias

| Rule | Evidence | Check |
|---|---|---|
| [TS-01](content/annual-window.md) | Calendar and postponement / Oferta y aplazamiento | FM only in odd terms, T1 skipped when deferred |
| [TS-02](content/prerequisites.md) | Strict prerequisites / Prerrequisitos | ST and AN together fail even when the load fits |
| [TS-03](content/corequisites.md) | Same-term pair / Pareja simultánea | FM alone and FL alone both fail |
| [TS-04](content/credit-cap.md) | Credit table / Créditos | Eight required courses, 18 credits in total |
| [TS-05](content/graduation-proof.md) | Optimality / Egreso mínimo | Lower bound and a schedule attaining it for each viable scenario |

## Why the calculation is exact / Por qué el cálculo es exacto

Each edge in the search adds one semester. Breadth-first search tries every legal subset of remaining courses, including taking none. Two states with the same completed courses, next semester parity and T1 exclusion have identical future choices. Retaining the first visit preserves the shortest path and stops infinite waiting. The search has at most 513 distinct states, two parities for each subset of eight courses plus one exceptional first term. Among equally early paths the program explores heavier terms first, then course codes in lexical order. Graduation is the only optimization target.

Cada paso añade un semestre. La búsqueda en anchura considera todos los grupos posibles, incluida la espera. Basta recordar las materias aprobadas, la paridad del próximo semestre y si está activa la excepción inicial. Dos estados con esos mismos datos ofrecen exactamente las mismas opciones. Conservar la primera visita evita ciclos de espera sin perder la ruta más corta. Hay como máximo 513 estados. Para desempatar se exploran antes los grupos de mayor carga y luego los códigos en orden alfabético. Solo se optimiza el semestre de egreso.

The tests independently enumerate assignments of course dates for 19 credit limits with and without deferral. The T6 witness at cap four remains valid for every higher limit, while TS-03 and TS-04 rule out smaller limits. This justifies the six-term bound for the independent check. The planner itself has no time horizon. Tests also compare the printed course weights and the four published schedules with executable results.

Las pruebas enumeran por separado asignaciones de fechas para 19 límites, con y sin aplazamiento. El ejemplo de T6 con cuatro créditos también cabe con cualquier límite mayor y las reglas TS-03 y TS-04 excluyen límites menores. Por eso la verificación independiente solo necesita explorar seis semestres. El motor no impone un horizonte. Las pruebas también comparan las cargas y los cuatro recorridos publicados con los resultados ejecutables.
