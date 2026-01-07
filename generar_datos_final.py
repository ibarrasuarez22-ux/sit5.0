# ==============================================================================
# PROYECTO SITS - MOTOR DE CÁLCULO INTEGRAL (SITS + MCR2030 + SENDAI)
# ==============================================================================
import pandas as pd
import geopandas as gpd
import os
import numpy as np
import unicodedata

# CONFIGURACIÓN
MUNICIPIO_OBJETIVO = '032' 
LOC_CABECERA = '0001'
FACTOR_URBANO = 1.048
FACTOR_RURAL = 1.012

# RUTAS
FILENAME_SHP_URB = "30m.shp"
FILENAME_SHP_RUR = "30l.shp"
PATH_CSV_URB = "data/tablas/conjunto_de_datos_ageb_urbana_30_cpv2020.csv"
PATH_CSV_RUR = "data/tablas/iter_veracruz_2020.csv"

def encontrar_archivo(nombre):
    if os.path.exists(nombre): return nombre
    for root, dirs, files in os.walk("."):
        if nombre in files: return os.path.join(root, nombre)
    return None

PATH_SHP_URB = encontrar_archivo(FILENAME_SHP_URB) or f"data/mapas/{FILENAME_SHP_URB}"
PATH_SHP_RUR = encontrar_archivo(FILENAME_SHP_RUR) or f"data/mapas/{FILENAME_SHP_RUR}"
PATH_CSV_URB = encontrar_archivo(os.path.basename(PATH_CSV_URB)) or PATH_CSV_URB
PATH_CSV_RUR = encontrar_archivo(os.path.basename(PATH_CSV_RUR)) or PATH_CSV_RUR

if not os.path.exists("output"): os.makedirs("output")

# --- FUNCIÓN DE LIMPIEZA MAESTRA ---
def limpiar_nombres_columnas(df):
    """
    1. Convierte a mayúsculas.
    2. Elimina espacios (strip).
    3. Elimina acentos y caracteres raros (Ñ -> N, ï»¿ENTIDAD -> ENTIDAD).
    """
    df.columns = df.columns.str.upper().str.strip()
    cols_nuevas = []
    for col in df.columns:
        desc = unicodedata.normalize('NFKD', col).encode('ASCII', 'ignore').decode('utf-8')
        cols_nuevas.append(desc)
    df.columns = cols_nuevas
    
    # Parche específico para INEGI (A veces la primera columna se rompe)
    if 'ENTIDAD' not in df.columns:
        if len(df.columns) > 0 and 'ENTIDAD' in df.columns[0]:
            df.rename(columns={df.columns[0]: 'ENTIDAD'}, inplace=True)
    return df

def procesar_indicadores(df):
    # VARIABLES COMPLETAS (SITS + MCR2030 + SENDAI)
    VARS = [
        'POBTOT', 'POBFEM', 'POBMAS', 'P_15YMAS', 'P15YM_AN', 'P15YM_SE', 
        'PDER_SS', 'TVIVPARHAB', 'VPH_PISOTI', 'VPH_NODREN', 'VPH_AGUAFV', 'VPH_S_ELEC',
        'VPH_REFRI', 'VPH_LAVAD', 'VPH_AUTOM', 'VPH_PC', 'VPH_1CUARTO',
        'VPH_TECHOLAM', 'VPH_TECHOPAL', 'VPH_TECHOPEC', 
        'VPH_PAREDLAM', 'VPH_PAREDDES', 'VPH_PAREDBAJ',
        'P3YM_HLI', 'POB_AFRO', 'PCON_DISC', 'HOGJEF_F', 'POB0_14', 'P_60YMAS',
        # Variables Resiliencia y Sendai
        'VPH_LENA', 'VPH_CARBON', 'VPH_CIST', 'VPH_TINACO', 'PEA', 'PDESOCUP', 'PE_INAC',
        'VPH_INTER', 'VPH_CEL' # Comunicación para Sendai
    ]
    
    for col in VARS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
    for col in ['POBTOT', 'TVIVPARHAB', 'P_15YMAS', 'PEA']:
        if col in df.columns: df[col] = df[col].replace(0, 1)

    def g(c): return df[c] if c in df.columns else 0

    # 1. INDICADORES SOCIALES (SITS/OPHI)
    df['CAR_EDU_20'] = (g('P15YM_AN') + g('P15YM_SE')) / df['P_15YMAS']
    df['CAR_SALUD_20'] = 1 - (g('PDER_SS') / df['POBTOT'])
    viv_mala = g('VPH_PISOTI') + g('VPH_TECHOLAM') + g('VPH_TECHOPAL') + \
               g('VPH_PAREDLAM') + g('VPH_PAREDDES') + (g('VPH_1CUARTO') * 1.5)
    df['CAR_VIV_20'] = viv_mala / df['TVIVPARHAB']
    serv_malos = g('VPH_AGUAFV') + g('VPH_NODREN') + g('VPH_S_ELEC') + g('VPH_LENA')
    df['CAR_SERV_20'] = (serv_malos / 4) / df['TVIVPARHAB']
    activos = g('VPH_REFRI') + g('VPH_LAVAD') + g('VPH_AUTOM') + g('VPH_PC')
    df['CAR_POBREZA_20'] = 1 - (activos / (4 * df['TVIVPARHAB']))
    
    cols_inds = ['CAR_EDU_20', 'CAR_SALUD_20', 'CAR_VIV_20', 'CAR_SERV_20', 'CAR_POBREZA_20']
    for c in cols_inds: df[c] = df[c].clip(0, 1)
    df['SITS_INDEX'] = df[cols_inds].mean(axis=1)

    # 2. INDICADORES RESILIENCIA (MCR2030)
    # A. Hídrica
    cap_agua = g('VPH_AGUAFV') + g('VPH_CIST') + g('VPH_TINACO')
    df['IND_RESILIENCIA_HIDRICA'] = (cap_agua / 2) / df['TVIVPARHAB'] 
    # B. Ambiental (Presión)
    contaminacion = g('VPH_LENA') + g('VPH_CARBON') + g('VPH_NODREN')
    df['IND_PRESION_AMBIENTAL'] = contaminacion / df['TVIVPARHAB']
    # C. Social (Riesgo)
    denom_eco = df['PEA'] if 'PEA' in df.columns else df['P_15YMAS']
    tasa_desempleo = g('PDESOCUP') / denom_eco
    df['IND_RIESGO_SOCIAL'] = (tasa_desempleo + df['CAR_VIV_20'] + df['CAR_EDU_20']) / 3

    # 3. INDICADORES MARCO DE SENDAI (NUEVOS)
    
    # Prioridad 1: Comprender el Riesgo (Vulnerabilidad Social Intrínseca)
    # Población que no puede evacuar por sí misma
    vuln_sendai = g('PCON_DISC') + g('P3YM_HLI') + g('P_60YMAS') + (g('POB0_14') * 0.5)
    df['SENDAI_P1_VULNERABILIDAD'] = vuln_sendai / df['POBTOT']
    
    # Prioridad 3: Invertir en Resiliencia (Fragilidad Física ante Clima)
    # Viviendas que colapsan con viento/agua
    frag_sendai = g('VPH_PAREDDES') + g('VPH_TECHOPAL') + g('VPH_TECHOPEC') + g('VPH_NODREN')
    df['SENDAI_P3_FRAGILIDAD'] = frag_sendai / df['TVIVPARHAB']
    
    # Prioridad 4: Capacidad de Respuesta (Falta de herramientas)
    # INVERSO: 1 - Capacidad (Internet + Celular + Auto + Agua Reservada)
    cap_resp = g('VPH_CEL') + g('VPH_INTER') + g('VPH_AUTOM') + g('VPH_CIST') + g('VPH_TINACO')
    df['SENDAI_P4_FALTACAPACIDAD'] = 1 - ((cap_resp / 5) / df['TVIVPARHAB'])

    # Normalización final de todos los índices extra
    extras = ['IND_RESILIENCIA_HIDRICA', 'IND_PRESION_AMBIENTAL', 'IND_RIESGO_SOCIAL',
              'SENDAI_P1_VULNERABILIDAD', 'SENDAI_P3_FRAGILIDAD', 'SENDAI_P4_FALTACAPACIDAD']
    for c in extras: df[c] = df[c].clip(0, 1)

    return df

def procesar_geo(shp_path, csv_path, tipo, filtro_mun, factor):
    print(f"📂 Procesando {tipo}...")
    try:
        shp = gpd.read_file(shp_path)
        try: df = pd.read_csv(csv_path, dtype=str, encoding='latin-1')
        except: df = pd.read_csv(csv_path, dtype=str, encoding='utf-8')
    except Exception as e:
        print(f"❌ Error leyendo archivos: {e}"); return None

    # Limpieza Correcta (KeyError fix)
    df = limpiar_nombres_columnas(df)

    if tipo == 'Urbano':
        df = df[(df['MUN'] == filtro_mun) & (df['MZA'] != '000')]
        df['CVEGEO'] = df['ENTIDAD'] + df['MUN'] + df['LOC'] + df['AGEB'] + df['MZA']
    else:
        df = df[df['MUN'] == filtro_mun]
        df = df[~df['LOC'].isin(['0000', '9998', '9999', LOC_CABECERA])]
        df['CVEGEO'] = df['ENTIDAD'] + df['MUN'] + df['LOC']

    df.rename(columns={'NOM_MUN':'NOM_MUN', 'NOM_LOC':'NOM_LOC', 'NOMGEO':'NOM_LOC'}, inplace=True)
    df = procesar_indicadores(df)
    final = shp.merge(df, on='CVEGEO', how='inner')
    final['TIPO'] = tipo
    
    def safe(c): return pd.to_numeric(final[c], errors='coerce').fillna(0) if c in final.columns else 0
    final['P20_TOT'] = safe('POBTOT')
    
    GRUPOS = {
        'POBTOT': 'P25_TOT', 'POBFEM': 'P25_FEM', 'POBMAS': 'P25_MAS',
        'P3YM_HLI': 'P25_IND', 'POB_AFRO': 'P25_AFRO', 'PCON_DISC': 'P25_DISC',
        'HOGJEF_F': 'P25_JEFAS', 'POB0_14': 'P25_NINOS', 'P_60YMAS': 'P25_MAYORES'
    }
    for v, s in GRUPOS.items(): final[s] = safe(v) * factor

    print(f"   ✅ {tipo} Procesado. Total Pob: {final['P25_TOT'].sum():,.0f}")
    return final

print(f"🚀 INICIANDO SITS - MOTOR INTEGRAL (SITS+MCR+SENDAI)")

u = procesar_geo(PATH_SHP_URB, PATH_CSV_URB, 'Urbano', MUNICIPIO_OBJETIVO, FACTOR_URBANO)
if u is not None:
    nom = u['NOM_MUN'].iloc[0] if 'NOM_MUN' in u.columns else "Municipio"
    u['NOM_LOC'] = nom + " (Cabecera)"
    u['CVE_AGEB'] = u.get('AGEB_y', u.get('AGEB', 'SN'))
    u.to_crs(epsg=4326).to_file("output/sits_capa_urbana.geojson", driver='GeoJSON')

r = procesar_geo(PATH_SHP_RUR, PATH_CSV_RUR, 'Rural', MUNICIPIO_OBJETIVO, FACTOR_RURAL)
if r is not None:
    r['CVE_AGEB'] = 'RURAL'
    r.to_crs(epsg=4326).to_file("output/sits_capa_rural.geojson", driver='GeoJSON')

print("\n🏁 BASE DE DATOS GENERADA CON ÉXITO.")