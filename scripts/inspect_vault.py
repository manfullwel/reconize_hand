"""
Utilitário de Inspeção do Cofre Biométrico DPAPI.

Este script é uma ferramenta local para inspecionar, descriptografar e verificar em
tempo real o conteúdo da assinatura biométrica salva no cofre criptografado AES-256-GCM + Windows DPAPI.

Como funciona a cadeia de segurança ao executar este script:
1. Lê o arquivo de semente envelopada 'config/.biometric_key.dpapi'.
2. Invoca a API nativa do Windows (crypt32.dll!CryptUnprotectData).
3. O Windows valida as credenciais da sessão do usuário atual.
4. O PBKDF2-HMAC-SHA512 deriva a chave de 256 bits a partir da semente recuperada.
5. O AES-256-GCM abre o arquivo 'config/vault.enc' e valida o tag de integridade.
"""

import os
import sys
import json

# Garante que a raiz do projeto esteja no caminho de busca de módulos
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

try:
    from src.biometric_vault import decrypt_biometric
except ImportError:
    print("[ERRO] Não foi possível importar 'decrypt_biometric'. Certifique-se de executar da raiz do projeto.")
    sys.exit(1)


def inspect_vault():
    print("=" * 65)
    print(" [VAULT] AUTO-CMDCAM - INSPECAO FORENSE DO COFRE BIOMETRICO (DPAPI)")
    print("=" * 65)
    
    dados = decrypt_biometric()
    
    if dados:
        print("\n[SUCESSO] Cofre descriptografado com sucesso via DPAPI da sua sessao Windows!\n")
        print(f"* Versao da Biometria : {dados.get('biometric_version', 'N/A')}")
        print(f"* Amostras Coletadas  : {dados.get('sample_count', 0)}")
        print("\n* Vetor de Caracteristicas (Medias R1..R6):")
        for idx, mean in enumerate(dados.get("means", []), 1):
            print(f"   - R{idx}: {mean:.6f}")
            
        print("\n* Desvios Padrao (Stds R1..R6):")
        for idx, std in enumerate(dados.get("stds", []), 1):
            print(f"   - S{idx}: {std:.6f}")
            
        print("\n--- JSON Bruto Descriptografado ---")
        print(json.dumps(dados, indent=2))
        print("=" * 65)
    else:
        print("\n[ERRO] Nao foi possivel descriptografar o cofre!")
        print("Causas possiveis:")
        print(" 1. O arquivo 'config/vault.enc' ou 'config/.biometric_key.dpapi' nao existe.")
        print(" 2. Acesso negado pelo DPAPI (execucao feita por outro usuario do Windows).")
        print(" 3. O cofre foi corrompido ou adulterado (falha no tag AES-GCM).")
        print("=" * 65)


if __name__ == "__main__":
    inspect_vault()
