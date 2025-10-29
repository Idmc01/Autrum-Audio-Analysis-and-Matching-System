import base64
import requests
import streamlit as st

SERVER_URL = "http://127.0.0.1:31080"  # ⚠️ ajusta si usas otro puerto/host

st.title("🎵 Autrum - Cliente Web")

option = st.radio("Seleccione una opción:", ["Almacenar audio", "Buscar audio"])

uploaded_file = st.file_uploader("Suba un archivo WAV", type=["wav"])

if uploaded_file:
    audio_bytes = uploaded_file.read()
    audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")

    st.audio(audio_bytes, format="audio/wav")

    if option == "Almacenar audio":
        name = st.text_input("Nombre del audio")
        description = st.text_area("Descripción")
        if st.button("Enviar al servidor"):
            response = requests.post(f"{SERVER_URL}/api/store", json={
                "name": name,
                "description": description,
                "audio_base64": audio_b64
            })
            st.write("Respuesta del servidor:")
            st.json(response.json())
            st.write("Código de estado:", response.status_code)

    elif option == "Buscar audio":
        if st.button("Buscar en servidor"):
            response = requests.post(f"{SERVER_URL}/api/search", json={
                "audio_base64": audio_b64
            })
            if response.status_code == 200:
                results = response.json().get("results", [])
                if not results:
                    st.warning("No se encontraron coincidencias.")
                for idx, item in enumerate(results, start=1):
                    st.subheader(f"Resultado {idx}")
                    st.write(f"📝 Nombre: {item.get('name')}")
                    st.write(f"📖 Descripción: {item.get('description')}")
                    st.write(f"✅ Confianza: {item.get('confidence', 'N/A')}%")
                    if "audio_base64" in item:
                        try:
                            audio_decoded = base64.b64decode(item["audio_base64"])
                            st.audio(audio_decoded, format="audio/wav")
                        except Exception:
                            st.error("Error al decodificar audio_base64 del resultado.")
            else:
                st.error(f"Error {response.status_code}: {response.text}")
