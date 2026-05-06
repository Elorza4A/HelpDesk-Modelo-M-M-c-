# Nombre: Alexis Felipe Elorza Obregón
# Matricula: 2024556
# Fecha: 05/05/2026
# Declaro que este código es de mi auditoría y ha sido desarrollado bajos los criterios de integridad académica de la FCFM.

import simpy
import numpy as np
import math

# ==========================================
# 1. CONFIGURACIÓN Y PARÁMETROS
# ==========================================
SIM_TIME = 10000     # Número de horas a simular
SERVERS = 3          # Número de técnicos en el Helpdesk
LAMBDAS = {"Nivel 3 (Alta)": 0.5, "Nivel 2 (Media)": 3.5, "Nivel 1 (Baja)": 5}
MU_INDIVIDUAL = {"Nivel 3 (Alta)": 1.5, "Nivel 2 (Media)": 3.0, "Nivel 1 (Baja)": 6.0}
TIPOS = ["Nivel 3 (Alta)", "Nivel 2 (Media)", "Nivel 1 (Baja)"]
PRIORIDAD = {"Nivel 3 (Alta)": 0, "Nivel 2 (Media)": 1, "Nivel 1 (Baja)": 2}

# ==========================================
# 2. CÁLCULOS TEÓRICOS INTEGRALES
# ==========================================
def calcular_teoria_completa(lambdas, mus, c):
    lambda_total = sum(lambdas.values())
    mu_prom = sum((lambdas[t]/lambda_total) * mus[t] for t in TIPOS)
    u = lambda_total / mu_prom
    rho_total = lambda_total / (c * mu_prom)
    
    # Probabilidad P0 y Erlang-C (Pq)
    p0 = 1 / (sum([(u**n)/math.factorial(n) for n in range(c)]) + (u**c/(math.factorial(c)*(1-rho_total))))
    Pq = (p0 * (u**c)) / (math.factorial(c) * (1 - rho_total))

    resultados = {}
    sigma_acum = 0
    
    for t in TIPOS:
        # Tiempos de espera (Wq y Ws)
        sigma_ant = sigma_acum
        sigma_act = sigma_ant + (lambdas[t] / (c * mus[t]))
        
        wq = (Pq / (c * mu_prom)) / ((1 - sigma_ant) * (1 - sigma_act))
        ws = wq + (1 / mus[t])
        
        # Cantidades (Lq y Ls) usando Ley de Little: L = lambda * W
        lq = lambdas[t] * wq
        ls = lambdas[t] * ws
        
        resultados[t] = {"Wq": wq*60, "Ws": ws*60, "Lq": lq, "Ls": ls}
        sigma_acum = sigma_act
        
    return resultados

# ==========================================
# 3. SIMULACIÓN CON RECOLECCIÓN DE MÉTRICAS
# ==========================================
class Helpdesk:
    def __init__(self, env, num_servers):
        self.env = env
        self.server = simpy.PriorityResource(env, num_servers)
        self.data = {t: {"wq": [], "ws": []} for t in TIPOS}

    def atender(self, tipo):
        yield self.env.timeout(np.random.exponential(1/MU_INDIVIDUAL[tipo]))

def cliente(env, tipo, helpdesk):
    arrival = env.now
    with helpdesk.server.request(priority=PRIORIDAD[tipo]) as req:
        yield req
        wait = env.now - arrival
        yield env.process(helpdesk.atender(tipo))
        total_time = env.now - arrival
        helpdesk.data[tipo]["wq"].append(wait)
        helpdesk.data[tipo]["ws"].append(total_time)

def generador(env, helpdesk, tipo, tasa):
    while True:
        yield env.timeout(np.random.exponential(1/tasa))
        env.process(cliente(env, tipo, helpdesk))

env = simpy.Environment()
hd = Helpdesk(env, SERVERS)
for t in TIPOS:
    env.process(generador(env, hd, t, LAMBDAS[t]))
env.run(until=SIM_TIME)

# ==========================================
# 5. RESULTADOS TEORICOS POR NIVEL DE PRIORIDAD
# ==========================================
def imprimir_analisis_utilizacion(lambdas, mus, c):
    print(f"\n{'ANÁLISIS DE UTILIZACIÓN DEL SISTEMA (CAPACIDAD)':^70}")
    print("=" * 70)
    print(f"{'Nivel':<18} | {'Lambda':<8} | {'Mu':<8} | {'Propia (ρk)':<12} | {'Acumulada (σk)':<12}")
    print("-" * 70)
    
    utilizacion_acumulada = 0
    for t in ["Nivel 3 (Alta)", "Nivel 2 (Media)", "Nivel 1 (Baja)"]:
        # Utilización propia: λ / (c * μ)
        utilizacion_propia = lambdas[t] / (c * mus[t])
        utilizacion_acumulada += utilizacion_propia
        
        print(f"{t:<18} | {lambdas[t]:<8.1f} | {mus[t]:<8.1f} | {utilizacion_propia*100:10.1f}% | {utilizacion_acumulada*100:10.1f}%")
    
    print("=" * 70)
    if utilizacion_acumulada < 1:
        print(f"SISTEMA ESTABLE: La carga total ({utilizacion_acumulada*100:.1f}%) es menor al 100%.")
    else:
        print(f"SISTEMA INESTABLE: La carga total supera el 100%. Las colas crecerán al infinito.")

# Llamada a la función
imprimir_analisis_utilizacion(LAMBDAS, MU_INDIVIDUAL, SERVERS)

##=========================================
# 6. COMPARACIÓN TEÓRICO vs SIMULADO POR NIVEL DE
# ==========================================
teoria = calcular_teoria_completa(LAMBDAS, MU_INDIVIDUAL, SERVERS)

print(f"\n{'MÉTRICAS POR NIVEL DE PRIORIDAD':^95}")
print("="*105)
print(f"{'Nivel':<18} | {'Wq (min)':<9} | {'Ws (min)':<9} | {'Lq (tickets)':<9} | {'Ls (tickets)':<9}")
print(f"{'':<18} | {'Teo | Sim':<9} | {'Teo | Sim':<9} | {'Teo | Sim':<12} | {'Teo | Sim':<12}")
print("-" * 105)

for t in TIPOS:
    # Simulación
    wqs = np.mean(hd.data[t]["wq"]) * 60
    wss = np.mean(hd.data[t]["ws"]) * 60
    lqs = LAMBDAS[t] * (wqs/60)
    lss = LAMBDAS[t] * (wss/60)
    
    # Teórico
    wqt, wst = teoria[t]["Wq"], teoria[t]["Ws"]
    lqt, lst = teoria[t]["Lq"], teoria[t]["Ls"]
    
    print(f"{t:<18} | {wqt:4.1f}|{wqs:4.1f} | {wst:4.1f}|{wss:4.1f} | {lqt:4.2f}|{lqs:4.2f} | {lst:4.2f}|{lss:4.2f}")
print("="*105)