"""
Exemplo prático de leitura do cofre biométrico DPAPI em qualquer módulo Python.
"""

from src.biometric_vault import decrypt_biometric

def main():
    # A chamada abaixo executa autonomamente todo o fluxo:
    # 1. Carrega 'config/.biometric_key.dpapi'
    # 2. Desembrulha a semente usando Windows DPAPI (CryptUnprotectData)
    # 3. Deriva a chave AES-256 via PBKDF2-HMAC-SHA512 (600.000 iterações)
    # 4. Decifra 'config/vault.enc' via AES-256-GCM e valida integridade
    dados_biometricos = decrypt_biometric()

    if dados_biometricos:
        print("[OK] Perfil biométrico carregado da memória segura:")
        print(f" - Quantidade de amostras: {dados_biometricos.get('sample_count')}")
        print(f" - Médias (Ratios R1..R6): {dados_biometricos.get('means')}")
    else:
        print("[AVISO] Nenhum perfil biométrico seguro foi encontrado ou o acesso foi negado pelo DPAPI.")

if __name__ == "__main__":
    main()
