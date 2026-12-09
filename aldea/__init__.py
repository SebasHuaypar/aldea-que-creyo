"""La Aldea Que Creyó: videojuego 3D en PyGame + PyOpenGL."""

# PyOpenGL llama a glGetError tras cada función de OpenGL; con decenas de miles de llamadas por cuadro eso era
# más del 60 % del tiempo de CPU. Se desactiva antes de que nadie importe OpenGL.
import OpenGL
OpenGL.ERROR_CHECKING = False
OpenGL.ERROR_LOGGING = False
