# Valores por defecto y validaciones minimas (necesario para WAV y mic)

# Son muy basicas, fallan si se les pasa parametros negativos o 0

# Default minimos
DEFAULT_SAMPLE_RATA = 44100
DEFAULT_BLOCKIZE = 2048
DEFAULT_WAV_MIXDOWN_MONO = True #Si el WAV es estereo, conviertelo a mono promediando canales

# Validaciones

def validate_sample_rate(sr: int):
	if not isinstance(sr, int) or sr <= 0:
		raise ValueError(f"Sample_rate invalido: {sr}. Debe de ser entero positiv")

def validare_blocksize(blocksize: int):
	if not isinstance(blocksize, int) or blocksize <= 0:
		raise ValueError(f"blocksize invalido: {blocksize}. Debe de ser entero positivo")

def validate_duration_seconds(duration: float):
	if not (isinstance(duration, int) or isinstance(duration, float)) or duration <= 0:
		raise ValueError(f"duration invalida: {duration}. Debe de ser numero positivo") 

def validate_nfft(nfft: int):
	if not isinstance(nfft, int) or nfft <= 0:
		raise ValueError(f"nfft invalidoÑ {nfft}. Debe ser entero positivo")
	if nfft % 2 != 0:
		raise ValueError(f"nfft debe de ser para para simplificar rfft -> se recibio {nfft}")
	
def validate_hop(hop: int, nfft: int):
	if not isinstance(hop,int) or hop <= 0:
		raise ValueError(f"hop invalido: {hop}. Debe de ser entero positivo")
	if hop > nfft:
		raise ValueError(f"hop no puede ser mayor que nfft (hop={hop}, nfft={nfft}).")