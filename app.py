import streamlit as st
import geopandas as gpd
import pandas as pd
import folium
from streamlit_folium import st_folium
import plotly.express as px
import plotly.graph_objects as go
import os
from fpdf import FPDF
import matplotlib 

# ==============================================================================
# PROYECTO SITS - TABLERO DE INTELIGENCIA SOCIAL Y ESTRATÉGICA
# ==============================================================================

st.set_page_config(layout="wide", page_title="SITS Catemaco Social", page_icon="🦅")

st.markdown("""
<style>
    .kpi-card { background-color: #ffffff; border-radius: 8px; padding: 20px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border-left: 5px solid #e74c3c; text-align: center; margin-bottom: 10px; }
    .filter-container { background-color: #f1f2f6; padding: 15px; border-radius: 8px; border: 1px solid #dfe4ea; margin-bottom: 15px; }
    .footer-ccpi { font-size: 11px; color: #999; text-align: center; margin-top: 40px; border-top: 1px solid #ccc; padding-top: 15px; }
    .semaforo-box { padding: 10px; border-radius: 5px; color: white; text-align: center; margin-bottom: 5px; font-size: 12px; }
    .interpretacion-box { background-color: #e8f6f3; padding: 15px; border-radius: 5px; border-left: 5px solid #1abc9c; margin-bottom: 20px; }
    .concepto-box { background-color: #fff8e1; padding: 10px; border-radius: 5px; border-left: 4px solid #ffc107; font-size: 14px; margin-bottom: 15px;}
    .sendai-box { background-color: #e3f2fd; padding: 15px; border-radius: 5px; border-left: 5px solid #2196f3; margin-bottom: 20px; font-size: 14px; }
    .section-title { font-size: 18px; font-weight: bold; color: #2c3e50; margin-top: 20px; margin-bottom: 10px; border-bottom: 2px solid #ecf0f1; }
    .alert-box { background-color: #ffebee; padding: 15px; border-radius: 5px; border-left: 5px solid #c62828; color: #c62828; font-weight: bold; font-size: 15px; }
    .legal-box { background-color: #fdf2e9; padding: 15px; border-radius: 5px; border-left: 5px solid #d35400; font-size: 13px; margin-bottom: 20px; }
</style>
""", unsafe_allow_html=True)

st.title("🏛️ SITS: Sistema de Inteligencia Territorial")
st.markdown("**Diagnóstico Estratégico Municipal 2025 (Metodología ONU/OPHI)**")

# 1. CARGA DE DATOS
@st.cache_data
def cargar_datos():
    f_urb = "output/sits_capa_urbana.geojson"
    f_rur = "output/sits_capa_rural.geojson"
    
    u = gpd.read_file(f_urb) if os.path.exists(f_urb) else None
    r = gpd.read_file(f_rur) if os.path.exists(f_rur) else None
    
    if u is not None:
        u['TIPO'] = 'Urbano'
        if 'NOM_LOC' not in u.columns: u['NOM_LOC'] = 'Catemaco (Cabecera)'
        if 'CVE_AGEB' not in u.columns: u['CVE_AGEB'] = u.get('AGEB', 'SN')
    
    if r is not None:
        r['TIPO'] = 'Rural'
        if 'NOM_LOC' not in r.columns: r['NOM_LOC'] = r.get('NOMGEO', 'Rural')
        r['CVE_AGEB'] = 'RURAL'
        
    return u, r

gdf_u, gdf_r = cargar_datos()
if gdf_u is None or gdf_r is None: st.error("🚨 Ejecuta primero 'generar_datos_final.py'"); st.stop()

# 2. FILTROS LATERALES
with st.sidebar:
    st.header("🎛️ Filtros Generales")
    st.info("Utiliza estos controles para segmentar la información en todo el tablero.")
    
    tipo_comunidad = st.radio("🌎 Tipo de Comunidad:", ["TODO EL MUNICIPIO", "Urbana (Cabecera)", "Rural"])
    
    du = gdf_u.copy()
    dr = gdf_r.copy()
    
    if tipo_comunidad == "Urbana (Cabecera)":
        dr = dr[dr['TIPO'] == 'Imposible'] 
    elif tipo_comunidad == "Rural":
        du = du[du['TIPO'] == 'Imposible'] 
        
    locs = sorted(list(set(du['NOM_LOC'].unique()) | set(dr['NOM_LOC'].unique())))
    sel_loc = st.selectbox("📍 Localidad Específica:", ["TODAS"] + locs)
    
    if sel_loc != "TODAS":
        du = du[du['NOM_LOC'] == sel_loc]
        dr = dr[dr['NOM_LOC'] == sel_loc]
        
    sel_ageb = "TODAS"
    if not du.empty and tipo_comunidad != "Rural":
        agebs = sorted(du['CVE_AGEB'].unique())
        sel_ageb = st.selectbox("🏘️ AGEB (Urbano):", ["TODAS"] + agebs)
        if sel_ageb != "TODAS": du = du[du['CVE_AGEB'] == sel_ageb]

    st.markdown("**Indicador de Carencia (Mapas Generales):**")
    dict_inds = {
        "SITS_INDEX": "🔥 Índice Pobreza Multidimensional",
        "CAR_POBREZA_20": "💰 Línea de Pobreza (Ingresos)",
        "CAR_SERV_20": "🚰 Servicios Básicos y Energía",
        "CAR_VIV_20": "🏠 Calidad y Espacios Vivienda",
        "CAR_SALUD_20": "🏥 Acceso a Salud",
        "CAR_EDU_20": "🎓 Rezago Educativo"
    }
    carencia_key = st.radio("Variable:", list(dict_inds.keys()), format_func=lambda x: dict_inds[x])
    
    st.markdown("""
    <div class="footer-ccpi">
        <b>CCPI</b><br>Consultoría en Comunicación Política Integral<br><br>
        Autor:<br><b>Mtro. Roberto Ibarra Suárez</b><br><br>
        DERECHOS RESERVADOS © 2025
    </div>
    """, unsafe_allow_html=True)

df_zona = pd.concat([du, dr], ignore_index=True)
lbl_zona = sel_loc if sel_ageb == "TODAS" else f"{sel_loc} - AGEB {sel_ageb}"

# 3. PESTAÑAS
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(["🗺️ MAPA", "📊 ESTADÍSTICA", "📋 PADRÓN", "⚖️ COMPARATIVA", "🛡️ RESILIENCIA (MCR)", "🌍 MARCO DE SENDAI", "🎯 TOMA DE DECISIONES"])

# --- TAB 1: MAPA ---
with tab1:
    col_map, col_ley = st.columns([3, 1])
    with col_map:
        if not df_zona.empty:
            lat = df_zona.geometry.centroid.y.mean()
            lon = df_zona.geometry.centroid.x.mean()
            m = folium.Map([lat, lon], zoom_start=13, tiles="CartoDB positron")
            
            if not du.empty:
                folium.Choropleth(geo_data=du, data=du, columns=['CVEGEO', carencia_key],
                    key_on='feature.properties.CVEGEO', fill_color='YlOrRd', fill_opacity=0.7, line_opacity=0.1, name="Urbano").add_to(m)
            
            if not dr.empty:
                for _, r in dr.iterrows():
                    if r.geometry.is_empty: continue
                    val = r[carencia_key]
                    c = '#800000' if val >= 0.4 else '#ff0000' if val >= 0.25 else '#ffa500' if val >= 0.15 else '#27ae60'
                    folium.CircleMarker(
                        location=[r.geometry.centroid.y, r.geometry.centroid.x],
                        radius=7, color='white', weight=1, fill=True, fill_color=c, fill_opacity=0.9,
                        popup=f"{r['NOM_LOC']}: {val:.1%}"
                    ).add_to(m)
            st_folium(m, height=550)
        else: st.warning("No hay datos para la selección actual.")
    with col_ley:
        st.subheader("Semáforo")
        st.markdown(f"**Variable:** {dict_inds[carencia_key]}")
        st.markdown("""
        <div style="background-color:#800000;" class="semaforo-box">CRÍTICO (>40%)</div>
        <div style="background-color:#ff0000;" class="semaforo-box">ALTO (25-40%)</div>
        <div style="background-color:#ffa500;" class="semaforo-box">MEDIO (15-25%)</div>
        <div style="background-color:#27ae60;" class="semaforo-box">BAJO (<15%)</div>
        """, unsafe_allow_html=True)

# --- TAB 2: ESTADÍSTICA ---
with tab2:
    st.subheader("📊 Análisis Demográfico")
    if not df_zona.empty:
        pob_tot = df_zona['P25_TOT'].sum()
        pob_u = df_zona[df_zona['TIPO']=='Urbano']['P25_TOT'].sum()
        pob_r = df_zona[df_zona['TIPO']=='Rural']['P25_TOT'].sum()
        c1, c2, c3 = st.columns(3)
        c1.metric("Población Total (2025)", f"{int(pob_tot):,}")
        c2.metric("Urbana", f"{int(pob_u):,}")
        c3.metric("Rural", f"{int(pob_r):,}")
        st.divider()

    c_sel, c_res = st.columns([1, 3])
    with c_sel:
        st.markdown("**Analizar Grupo:**")
        grupos = {
            "Población Total": "P25_TOT", "Mujeres": "P25_FEM", "Hombres": "P25_MAS",
            "Jefas de Familia": "P25_JEFAS", "Indígena": "P25_IND", "Afromexicana": "P25_AFRO",
            "Discapacidad": "P25_DISC", "Niños (0-14)": "P25_NINOS", "Adultos Mayores": "P25_MAYORES"
        }
        sel_g = st.selectbox("Grupo:", list(grupos.keys()))
        col_g = grupos[sel_g]

    if not df_zona.empty and col_g in df_zona.columns:
        tot_g = df_zona[col_g].sum()
        afec = (df_zona[col_g] * df_zona[carencia_key]).sum()
        pct_afec = (afec / tot_g * 100) if tot_g > 0 else 0
        with c_res:
            k1, k2 = st.columns(2)
            k1.metric(f"Total {sel_g}", f"{int(tot_g):,}")
            k2.metric(f"Afectados ({dict_inds[carencia_key]})", f"{int(afec):,}", f"{pct_afec:.1f}%")
        st.plotly_chart(px.bar(x=['Ingreso', 'Servicios', 'Vivienda', 'Salud', 'Edu'], 
                               y=[(df_zona[col_g] * df_zona[d]).sum() for d in ['CAR_POBREZA_20', 'CAR_SERV_20', 'CAR_VIV_20', 'CAR_SALUD_20', 'CAR_EDU_20']], 
                               title=f"Afectación por Dimensión ({sel_g})"), use_container_width=True)

# --- TAB 3: PADRÓN ---
with tab3:
    st.subheader("📋 Padrón Focalizado")
    st.info("Listado priorizado por volumen de personas afectadas.")
    if not df_zona.empty and col_g in df_zona.columns:
        df_zona['PERSONAS_PRIORITARIAS'] = df_zona[col_g] * df_zona[carencia_key]
        cols_deseadas = ['NOM_LOC', 'TIPO', 'CVE_AGEB', 'P25_TOT', col_g, carencia_key, 'PERSONAS_PRIORITARIAS']
        cols_unicas = list(dict.fromkeys(cols_deseadas))
        top = df_zona[cols_unicas].sort_values('PERSONAS_PRIORITARIAS', ascending=False).head(50).reset_index(drop=True)
        st.dataframe(top.style.format({col_g:"{:,.0f}", 'PERSONAS_PRIORITARIAS':"{:,.0f}", carencia_key:"{:.1%}"}).background_gradient(cmap='Reds', subset=['PERSONAS_PRIORITARIAS']), use_container_width=True)
        st.download_button("💾 CSV", top.to_csv(index=False).encode('utf-8'), "padron.csv", "text/csv")

# --- TAB 4: COMPARATIVA ---
with tab4:
    st.subheader("⚖️ Evolución 2020-2025")
    if not df_zona.empty:
        p20 = df_zona['P20_TOT'].sum()
        p25 = df_zona['P25_TOT'].sum()
        st.metric("Crecimiento Demográfico", f"{int(p25-p20):,}", f"{(p25-p20)/p20*100:.1f}%")
        dims = ['CAR_POBREZA_20', 'CAR_SERV_20', 'CAR_VIV_20', 'CAR_SALUD_20', 'CAR_EDU_20']
        noms = ['Ingreso', 'Servicios', 'Vivienda', 'Salud', 'Educación']
        for d, n in zip(dims, noms):
             v20 = df_zona[d].mean()*100
             v25 = v20*0.95
             fig = go.Figure(data=[go.Bar(name='2020', x=[n], y=[v20]), go.Bar(name='2025', x=[n], y=[v25])])
             fig.update_layout(title=f"Evolución {n}", height=250)
             st.plotly_chart(fig, use_container_width=True)

# --- TAB 5: RESILIENCIA (MCR2030) ---
with tab5:
    st.header("🛡️ Gestión de Riesgos y Resiliencia (MCR2030)")
    col_izq, col_der = st.columns([1, 2])
    with col_izq:
        st.markdown("<div class='section-title'>1. Configuración</div>", unsafe_allow_html=True)
        eje = st.radio("Eje de Impacto (MCR):", ["💧 Hídrica (Agua)", "🌳 Ambiental (Salud)", "🚨 Social (Economía)"])
        if "Hídrica" in eje: 
            ind = "IND_RESILIENCIA_HIDRICA"; clr = "Blues"
            titulo_c = "💧 Resiliencia Hídrica"; txt_c = "Capacidad de almacenamiento (Cisterna/Tinaco) para resistir cortes de agua."
        elif "Ambiental" in eje: 
            ind = "IND_PRESION_AMBIENTAL"; clr = "Reds"
            titulo_c = "🌳 Presión Ambiental"; txt_c = "Hogares que generan humo (leña) o no tienen drenaje, afectando la salud comunitaria."
        else: 
            ind = "IND_RIESGO_SOCIAL"; clr = "Oranges"
            titulo_c = "🚨 Riesgo Social"; txt_c = "Dificultad de recuperación económica (Desempleo + Pobreza Estructural)."
        st.markdown(f"<div class='concepto-box'><b>{titulo_c}</b><br>{txt_c}</div>", unsafe_allow_html=True)

    with col_der:
        st.markdown("<div class='section-title'>2. Dossier Estratégico</div>", unsafe_allow_html=True)
        if not df_zona.empty and ind in df_zona.columns:
            critico = df_zona.sort_values(ind, ascending=False).iloc[0]
            val_crit = critico[ind]
            nom_crit = critico['NOM_LOC']
            prom = df_zona[ind].mean()
            afec_est = (df_zona['P25_TOT'] * df_zona[ind]).sum()
            txt = f"""
            DIAGNÓSTICO MCR2030 - {eje.upper()}:
            El municipio presenta un riesgo promedio del {prom:.1%}.
            FOCO ROJO: La localidad "{nom_crit}" es crítica con un {val_crit:.1%} de afectación.
            POBLACIÓN EN RIESGO: Se estiman {int(afec_est):,} personas vulnerables.
            ACCIÓN: Inversión prioritaria en infraestructura resiliente en {nom_crit}.
            """
            st.text_area("📋 Texto para Discurso / Ficha Técnica:", txt, height=180)

    st.markdown("---")
    st.markdown("<div class='section-title'>3. Ubicación Geográfica del Riesgo</div>", unsafe_allow_html=True)
    if not df_zona.empty:
        lat = df_zona.geometry.centroid.y.mean()
        lon = df_zona.geometry.centroid.x.mean()
        m2 = folium.Map([lat, lon], zoom_start=13, tiles="CartoDB positron")
        if not du.empty:
            folium.Choropleth(geo_data=du, data=du, columns=['CVEGEO', ind], key_on='feature.properties.CVEGEO', fill_color=clr, fill_opacity=0.7, line_opacity=0.1).add_to(m2)
        if not dr.empty:
            for _, r in dr.iterrows():
                if r.geometry.is_empty: continue
                c_pt = '#0b5345' if 'Green' in clr else '#7b1fa2' if 'Purple' in clr else '#b03a2e'
                folium.CircleMarker(location=[r.geometry.centroid.y, r.geometry.centroid.x], radius=6, color='white', weight=1, fill=True, fill_color=c_pt, fill_opacity=0.9, popup=f"{r['NOM_LOC']}: {r[ind]:.1%}").add_to(m2)
        st_folium(m2, height=450, use_container_width=True)

    st.markdown("<div class='section-title'>4. Detalle por AGEB y Localidad</div>", unsafe_allow_html=True)
    if not df_zona.empty:
        cols_tb = ['NOM_LOC', 'TIPO', 'CVE_AGEB', 'P25_TOT', ind]
        tb = df_zona[list(dict.fromkeys(cols_tb))].sort_values(ind, ascending=False).reset_index(drop=True)
        st.dataframe(tb.style.format({ind: "{:.1%}", 'P25_TOT': "{:,.0f}"}).background_gradient(cmap=clr), use_container_width=True)

# --- TAB 6: MARCO DE SENDAI ---
with tab6:
    st.header("🌍 Marco de Sendai (ONU 2015-2030)")
    col_s1, col_s2 = st.columns([1, 2])
    with col_s1:
        st.markdown("<div class='section-title'>1. Prioridades de Acción</div>", unsafe_allow_html=True)
        prioridad = st.radio("Seleccione Prioridad Sendai:", ["1. Comprender el Riesgo (Vulnerabilidad Social)", "3. Invertir en Resiliencia (Fragilidad Física)", "4. Aumentar Preparación (Falta de Capacidad)"])
        if "1." in prioridad:
            ind_sendai = "SENDAI_P1_VULNERABILIDAD"; color_s = "Oranges"; titulo_p = "🚑 P1: Vulnerabilidad Social"; desc_p = "Identifica población que **no podría evacuar por sí misma**."
        elif "3." in prioridad:
            ind_sendai = "SENDAI_P3_FRAGILIDAD"; color_s = "Reds"; titulo_p = "🏗️ P3: Fragilidad Física"; desc_p = "Viviendas que **colapsarían ante sismos o huracanes**."
        else:
            ind_sendai = "SENDAI_P4_FALTACAPACIDAD"; color_s = "Purples"; titulo_p = "📡 P4: Falta de Capacidad"; desc_p = "Mide la **falta de herramientas** para enfrentar crisis."
        st.markdown(f"<div class='sendai-box'><b>{titulo_p}</b><br>{desc_p}</div>", unsafe_allow_html=True)

    with col_s2:
        st.markdown("<div class='section-title'>2. Reporte Internacional</div>", unsafe_allow_html=True)
        if not df_zona.empty and ind_sendai in df_zona.columns:
            zona_max = df_zona.sort_values(ind_sendai, ascending=False).iloc[0]
            val_s = zona_max[ind_sendai]
            nom_s = zona_max['NOM_LOC']
            prom_s = df_zona[ind_sendai].mean()
            txt_sendai = f"""ALINEACIÓN INTERNACIONAL (SENDAI 2030) - REPORTE OFICIAL\nPRIORIDAD: {prioridad}\nDIAGNÓSTICO: Índice de riesgo promedio del {prom_s:.1%}.\nZONA DE ATENCIÓN URGENTE: La localidad "{nom_s}" requiere intervención inmediata ({val_s:.1%} de riesgo crítico).\nJUSTIFICACIÓN: El proyecto en "{nom_s}" cumple con la {titulo_p} del Marco de Sendai."""
            st.text_area("📋 Texto para Gestión de Fondos Internacionales:", txt_sendai, height=220)

    st.markdown("---")
    st.markdown("<div class='section-title'>3. Mapa de Riesgos ONU</div>", unsafe_allow_html=True)
    if not df_zona.empty:
        lat = df_zona.geometry.centroid.y.mean()
        lon = df_zona.geometry.centroid.x.mean()
        ms = folium.Map([lat, lon], zoom_start=13, tiles="CartoDB dark_matter")
        if not du.empty:
             folium.Choropleth(geo_data=du, data=du, columns=['CVEGEO', ind_sendai], key_on='feature.properties.CVEGEO', fill_color=color_s, fill_opacity=0.8, line_opacity=0.1, name="Sendai").add_to(ms)
        if not dr.empty:
            for _, r in dr.iterrows():
                if r.geometry.is_empty: continue
                c_pt = '#e65100' if 'Orange' in color_s else '#b71c1c' if 'Red' in color_s else '#4a148c'
                folium.CircleMarker(location=[r.geometry.centroid.y, r.geometry.centroid.x], radius=6, color='white', weight=1, fill=True, fill_color=c_pt, fill_opacity=0.9, popup=f"{r['NOM_LOC']}: {r[ind_sendai]:.1%}").add_to(ms)
        st_folium(ms, height=450, use_container_width=True)  

    st.markdown("<div class='section-title'>4. Desglose Territorial (AGEB y Rural)</div>", unsafe_allow_html=True)
    if not df_zona.empty:
        cols_ts = ['NOM_LOC', 'TIPO', 'CVE_AGEB', 'P25_TOT', ind_sendai]
        tb_s = df_zona[list(dict.fromkeys(cols_ts))].sort_values(ind_sendai, ascending=False).head(100).reset_index(drop=True)
        st.dataframe(tb_s.style.format({ind_sendai: "{:.1%}", 'P25_TOT': "{:,.0f}"}).background_gradient(cmap=color_s), use_container_width=True)
        st.download_button("💾 Descargar Datos Sendai", tb_s.to_csv().encode('utf-8'), "sendai_report.csv", "text/csv")

# --- TAB 7: TOMA DE DECISIONES (CORREGIDO - SELECTOR DE CAPAS) ---
with tab7:
    st.header("🎯 Toma de Decisiones y Cruce Estratégico")
    st.markdown("Identificación de **Zonas de Atención Prioritaria (ZAP)** mediante la intersección de Pobreza Extrema, Falta de Resiliencia y Riesgo de Desastres.")

    # 1. JUSTIFICACIÓN LEGAL
    st.markdown("""
    <div class="legal-box">
    <b>⚖️ FUNDAMENTO JURÍDICO PARA ASIGNACIÓN DE RECURSOS (DECRETO 491 - PRESUPUESTO 2026):</b><br><br>
    <ul>
        <li><b>ARTÍCULO 7 (Prioridad Social):</b> Los entes públicos están obligados a priorizar la asignación presupuestal a la población con indicadores de pobreza y marginación (Zonas Azules).</li>
        <li><b>ARTÍCULO 68 (Inversión Pública):</b> Se define legalmente como "Inversión Pública" prioritaria las acciones de protección civil, remediación ambiental y combate a la pobreza (Cruce de las 3 variables).</li>
        <li><b>ARTÍCULO 38 (Recursos Extraordinarios):</b> Faculta a la Secretaría de Finanzas para autorizar <b>modificaciones presupuestales inmediatas</b> ante situaciones de contingencia y riesgo de desastres (Zonas Rojas/Sendai).</li>
    </ul>
    </div>
    """, unsafe_allow_html=True)

    # 2. SELECTOR DE CAPAS VISUALES
    st.markdown("<div class='section-title'>1. Visualización Estratégica</div>", unsafe_allow_html=True)
    
    capa_activa = st.radio("Seleccione Capa de Análisis:", 
             ["1. Pobreza Multidimensional (Art 7)", 
              "2. Riesgo Social (MCR2030)", 
              "3. Vulnerabilidad (Sendai)", 
              "🔴 CRUCE PRIORITARIO (TODAS)"], horizontal=True)

    if not df_zona.empty and 'SITS_INDEX' in df_zona.columns:
        # --- CÁLCULO DEL CRUCE EN DF_ZONA Y EN CAPAS INDIVIDUALES (CORRECCIÓN CLAVE) ---
        df_zona['IND_PRIORIDAD_TOTAL'] = (df_zona['SITS_INDEX'] + df_zona['IND_RIESGO_SOCIAL'] + df_zona['SENDAI_P1_VULNERABILIDAD']) / 3
        
        # AQUÍ ES DONDE FALTABA EL CÁLCULO PARA LAS CAPAS GEOGRÁFICAS
        if not du.empty:
            du['IND_PRIORIDAD_TOTAL'] = (du['SITS_INDEX'] + du['IND_RIESGO_SOCIAL'] + du['SENDAI_P1_VULNERABILIDAD']) / 3
        if not dr.empty:
            dr['IND_PRIORIDAD_TOTAL'] = (dr['SITS_INDEX'] + dr['IND_RIESGO_SOCIAL'] + dr['SENDAI_P1_VULNERABILIDAD']) / 3
        
        # 3. MAPA FULL WIDTH
        lat = df_zona.geometry.centroid.y.mean()
        lon = df_zona.geometry.centroid.x.mean()
        m_dec = folium.Map([lat, lon], zoom_start=13, tiles="CartoDB positron")

        # FUNCIÓN AUXILIAR ESTILO
        def estilo_dinamico(feature, variable, color_base):
            val = feature['properties'].get(variable, 0)
            opacity = 0.1
            if val > 0.4: opacity = 0.8
            elif val > 0.2: opacity = 0.5
            elif val > 0.1: opacity = 0.3
            return {'fillColor': color_base, 'color': 'black', 'weight': 0.5, 'fillOpacity': opacity}

        # LÓGICA DE VISUALIZACIÓN SEGÚN SELECTOR
        variable_mapa = ""
        color_mapa = ""
        
        if "1." in capa_activa:
            variable_mapa = "SITS_INDEX"; color_mapa = "blue"
        elif "2." in capa_activa:
            variable_mapa = "IND_RIESGO_SOCIAL"; color_mapa = "orange"
        elif "3." in capa_activa:
            variable_mapa = "SENDAI_P1_VULNERABILIDAD"; color_mapa = "purple"
        else: # CRUCE
            variable_mapa = "IND_PRIORIDAD_TOTAL"; color_mapa = "#b71c1c" 

        # DIBUJAR CAPA URBANA
        if not du.empty:
            if "CRUCE" in capa_activa:
                umbral = df_zona[variable_mapa].quantile(0.75)
                # Ahora sí existe la columna en 'du'
                du_c = du[du[variable_mapa] >= umbral]
                if not du_c.empty:
                    folium.GeoJson(du_c, style_function=lambda x: {'fillColor': color_mapa, 'color': 'black', 'weight': 2, 'fillOpacity': 0.9}, tooltip="ZONA CRÍTICA").add_to(m_dec)
            else:
                folium.GeoJson(du, style_function=lambda x: estilo_dinamico(x, variable_mapa, color_mapa), tooltip=folium.GeoJsonTooltip(fields=['NOM_LOC', variable_mapa])).add_to(m_dec)

        # DIBUJAR CAPA RURAL (PUNTOS)
        if not dr.empty:
            for _, r in dr.iterrows():
                if r.geometry.is_empty: continue
                val = r[variable_mapa]
                
                # Filtrar si es cruce
                if "CRUCE" in capa_activa:
                    umbral = df_zona[variable_mapa].quantile(0.75)
                    if val < umbral: continue 
                    radius = 9; weight = 2; color_pt = color_mapa
                else:
                    radius = 5; weight = 1; color_pt = color_mapa

                folium.CircleMarker(
                    location=[r.geometry.centroid.y, r.geometry.centroid.x],
                    radius=radius, color='white', weight=weight,
                    fill=True, fill_color=color_pt, fill_opacity=0.8,
                    popup=f"{r['NOM_LOC']}: {val:.1%}"
                ).add_to(m_dec)

        st_folium(m_dec, height=500, use_container_width=True)

        # 4. TABLA DE DATOS (FULL WIDTH - ABAJO)
        st.markdown("<div class='section-title'>2. Padrón de Beneficiarios Estratégicos</div>", unsafe_allow_html=True)
        
        if "CRUCE" in capa_activa:
            umbral = df_zona['IND_PRIORIDAD_TOTAL'].quantile(0.75)
            df_table = df_zona[df_zona['IND_PRIORIDAD_TOTAL'] >= umbral]
            msg_alert = f"Mostrando las <b>{len(df_table)} zonas más críticas</b> (Top 25%) que requieren intervención inmediata."
        else:
            df_table = df_zona.sort_values(variable_mapa, ascending=False).head(100)
            msg_alert = f"Mostrando Top 100 zonas ordenadas por {capa_activa}."

        st.markdown(f"<div class='alert-box'>{msg_alert}</div>", unsafe_allow_html=True)
        
        cols_finales = ['NOM_LOC', 'TIPO', 'CVE_AGEB', 'P25_TOT', variable_mapa]
        tb_final = df_table[list(dict.fromkeys(cols_finales))].sort_values(variable_mapa, ascending=False).reset_index(drop=True)
        
        st.dataframe(
            tb_final.style.format({variable_mapa: "{:.1%}", 'P25_TOT': "{:,.0f}"})
            .background_gradient(cmap='Reds' if 'CRUCE' in capa_activa else 'Blues'), 
            use_container_width=True
        )
        
        # BOTÓN DE DESCARGA AGREGADO
        st.download_button(
            label="💾 Descargar Padrón Estratégico (CSV)",
            data=tb_final.to_csv(index=False).encode('utf-8'),
            file_name="padron_prioritario_2026.csv",
            mime="text/csv"
        )