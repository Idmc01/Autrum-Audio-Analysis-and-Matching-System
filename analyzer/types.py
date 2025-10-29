# Estructura para el audio en memoria y ajustes para la entrada en mic

# Tipo sample se anota como string. Cuando se tenga numpy se puede cambiarlo a numpy.ndarray

from dataclasses import dataclass
from typing import Optional

@dataclass
class AudioData:
	# Audio mono en memoria
	samples: "numpy.ndarray" # dtype = float32
	sample_rate: int

@dataclass
class MicInputSettings:
	#Ajustes de captura de mic
	sample_rate: int = 44100
	blocksize: int = 2048
	device: Optional[str] = None
