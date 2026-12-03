# Programación orientada a objetos

## Interfaces

Una interfaz describe un conjunto de operaciones que una clase debe proporcionar. Indica qué se puede hacer con un objeto, pero no obliga a que varias clases compartan el mismo estado interno.

Una clase puede implementar más de una interfaz. Esto permite que clases distintas ofrezcan capacidades comunes aunque tengan implementaciones diferentes.

## Clases abstractas

Una clase abstracta puede combinar operaciones abstractas, que las subclases deben completar, con métodos que ya tienen una implementación. También puede guardar estado común para sus subclases.

Se utiliza cuando varias clases relacionadas comparten parte de su comportamiento y conviene definir una base común.

## Ejemplo breve

```java
interface Volador {
    void volar();
}

abstract class Ave {
    abstract void emitirSonido();
}
```

El ejemplo solo sirve para comparar las dos declaraciones. La interfaz expresa una capacidad; la clase abstracta puede representar una base compartida.
