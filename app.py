import streamlit as st
import pandas as pd
import os
import tempfile
from datetime import datetime
from analysis import process_video
import matplotlib.pyplot as plt
import io

# Konfigurasi halaman
st.set_page_config(
    page_title="Sistem Analisis Produktivitas Karyawan",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Styling
st.markdown("""
    <style>
    .metric-container { 
        background-color: #f0f2f6; 
        padding: 20px; 
        border-radius: 10px; 
        margin: 10px 0;
    }
    .good { color: #28a745; }
    .warning { color: #ffc107; }
    .danger { color: #dc3545; }
    </style>
""", unsafe_allow_html=True)

# Header
st.title("📊 Sistem Analisis Produktivitas Karyawan")
st.markdown("Analisis data produktivitas karyawan dari video CCTV menggunakan AI")

# Sidebar untuk informasi
with st.sidebar:
    st.header("ℹ️ Informasi")
    st.markdown("""
    **Sistem ini menganalisis:**
    - ✅ Waktu kerja setiap karyawan
    - ✅ Waktu istirahat
    - ✅ Tingkat produktivitas
    - ✅ Video dengan annotasi
    """)
    st.markdown("---")
    st.markdown("**Cara Penggunaan:**")
    st.markdown("1. Upload video CCTV (MP4, MOV, atau AVI)")
    st.markdown("2. Klik 'Mulai Analisis'")
    st.markdown("3. Tunggu proses selesai")
    st.markdown("4. Download hasil dan laporan")

# Initialize session state
if "analysis_running" not in st.session_state:
    st.session_state["analysis_running"] = False
if "results" not in st.session_state:
    st.session_state["results"] = None
if "upload_time" not in st.session_state:
    st.session_state["upload_time"] = None

# Main content
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📹 Upload Video CCTV")
    uploaded_file = st.file_uploader(
        "Pilih file video",
        type=["mp4", "mov", "avi"],
        help="Format: MP4, MOV, atau AVI. Maksimal ukuran sesuai sistem"
    )

with col2:
    st.subheader("⚙️ Pengaturan")
    st.markdown("")
    st.markdown("")
    if st.button("🔄 Reset", use_container_width=True):
        st.session_state.results = None
        st.session_state.analysis_running = False
        st.experimental_rerun()

# Processing
if uploaded_file is not None:
    file_size_mb = len(uploaded_file.getvalue()) / (1024 * 1024)
    st.info(f"📄 File terdeteksi: **{uploaded_file.name}** ({file_size_mb:.2f} MB)")
    
    if not st.session_state.analysis_running:
        if st.button("🚀 Mulai Analisis", use_container_width=True, type="primary"):
            st.session_state.analysis_running = True
            st.session_state.upload_time = datetime.now()
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            try:
                # Save temp file
                status_text.text("💾 Menyimpan file...")
                progress_bar.progress(10)
                
                tfile = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
                tfile.write(uploaded_file.read())
                video_path = tfile.name
                
                # Process video
                status_text.text("🎬 Memproses video dengan AI...")
                progress_bar.progress(50)
                
                output_video_path, summary_df = process_video(video_path)
                
                status_text.text("✅ Menganalisis data...")
                progress_bar.progress(90)
                
                st.session_state["results"] = (output_video_path, summary_df)
                
                # Cleanup
                progress_bar.progress(100)
                status_text.text("✨ Selesai!")
                os.remove(video_path)
                
                st.success("✅ Analisis selesai!")
                st.experimental_rerun()
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                st.session_state.analysis_running = False

# Display results
if st.session_state.results:
    output_video_path, summary_df = st.session_state.results
    
    # Tabs untuk organizing content
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Ringkasan", 
        "🎥 Video Hasil",
        "📈 Grafik",
        "💾 Export"
    ])
    
    with tab1:
        st.subheader("�� Hasil Analisis Produktivitas")
        
        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        
        total_workers = len(summary_df)
        avg_productivity = summary_df["Produktivitas (%)"].mean()
        total_time = summary_df["Total (detik)"].sum()
        total_work = summary_df["Waktu Kerja (detik)"].sum()
        
        with col1:
            st.metric("👥 Total Karyawan", total_workers)
        
        with col2:
            st.metric("📊 Produktivitas Rata-rata", f"{avg_productivity:.1f}%")
        
        with col3:
            st.metric("⏱️ Total Waktu (jam)", f"{total_time/3600:.1f}")
        
        with col4:
            st.metric("💼 Total Kerja (jam)", f"{total_work/3600:.1f}")
        
        # Summary table
        st.markdown("**📋 Detail Setiap Karyawan:**")
        
        # Format untuk display
        display_df = summary_df.copy()
        display_df["Waktu Kerja (jam)"] = (display_df["Waktu Kerja (detik)"] / 3600).round(2)
        display_df["Waktu Istirahat (jam)"] = (display_df["Waktu Istirahat (detik)"] / 3600).round(2)
        display_df["Total (jam)"] = (display_df["Total (detik)"] / 3600).round(2)
        
        # Color coding untuk produktivitas
        def color_productivity(val):
            if val >= 75:
                return 'background-color: #d4edda'  # Green
            elif val >= 60:
                return 'background-color: #fff3cd'  # Yellow
            else:
                return 'background-color: #f8d7da'  # Red
        
        styled_df = display_df.style.map(
            color_productivity,
            subset=["Produktivitas (%)"]
        )
        
        st.dataframe(
            styled_df,
            use_container_width=True
        )
        
        # Insights
        st.markdown("---")
        st.subheader("💡 Insights")
        
        col1, col2 = st.columns(2)
        
        with col1:
            top_worker = summary_df.loc[summary_df["Produktivitas (%)"].idxmax()]
            st.success(f"""
            **⭐ Karyawan Terproduktif:**
            
            {top_worker['ID Pekerja']}
            
            Produktivitas: **{top_worker['Produktivitas (%)']:.1f}%**
            """)
        
        with col2:
            bottom_worker = summary_df.loc[summary_df["Produktivitas (%)"].idxmin()]
            if bottom_worker['Produktivitas (%)'] < 60:
                st.warning(f"""
                **⚠️ Karyawan Butuh Perhatian:**
                
                {bottom_worker['ID Pekerja']}
                
                Produktivitas: **{bottom_worker['Produktivitas (%)']:.1f}%**
                """)
            else:
                st.info(f"""
                **✓ Semua Karyawan Produktif**
                
                Produktivitas Terendah: {bottom_worker['Produktivitas (%)']:.1f}%
                """)
    
    with tab2:
        st.subheader("🎥 Video Analisis")
        st.markdown("Warna **Hijau** = Sedang Bekerja | Warna **Merah** = Istirahat")
        st.video(output_video_path)
    
    with tab3:
        st.subheader("📈 Visualisasi Data")
        
        col1, col2 = st.columns(2)
        
        # Chart 1: Produktivitas per karyawan
        with col1:
            fig, ax = plt.subplots(figsize=(10, 5))
            workers = summary_df["ID Pekerja"].tolist()
            productivity = summary_df["Produktivitas (%)"].tolist()
            
            colors = ['#28a745' if p >= 75 else '#ffc107' if p >= 60 else '#dc3545' for p in productivity]
            ax.bar(range(len(workers)), productivity, color=colors)
            ax.axhline(y=75, color='green', linestyle='--', alpha=0.5, label='Target 75%')
            ax.set_xticks(range(len(workers)))
            ax.set_xticklabels(workers, rotation=45)
            ax.set_ylabel('Produktivitas (%)')
            ax.set_title('Produktivitas Setiap Karyawan')
            ax.set_ylim(0, 100)
            ax.legend()
            plt.tight_layout()
            st.pyplot(fig)
        
        # Chart 2: Waktu kerja vs istirahat
        with col2:
            fig, ax = plt.subplots(figsize=(10, 5))
            workers = summary_df["ID Pekerja"].tolist()
            work = (summary_df["Waktu Kerja (detik)"] / 3600).tolist()
            rest = (summary_df["Waktu Istirahat (detik)"] / 3600).tolist()
            
            x = range(len(workers))
            ax.bar(x, work, label='Kerja', color='#28a745')
            ax.bar(x, rest, bottom=work, label='Istirahat', color='#dc3545')
            ax.set_xticks(x)
            ax.set_xticklabels(workers, rotation=45)
            ax.set_ylabel('Waktu (jam)')
            ax.set_title('Perbandingan Waktu Kerja vs Istirahat')
            ax.legend()
            plt.tight_layout()
            st.pyplot(fig)
    
    with tab4:
        st.subheader("💾 Export Data")
        
        # CSV Export
        csv_buffer = io.BytesIO()
        summary_df.to_csv(csv_buffer, index=False)
        csv_buffer.seek(0)
        
        st.download_button(
            label="📥 Download sebagai CSV",
            data=csv_buffer.getvalue(),
            file_name=f"produktivitas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )
        
        # Excel Export (jika xlsxwriter tersedia)
        try:
            import openpyxl
            from openpyxl.styles import PatternFill
            
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                summary_df.to_excel(writer, index=False, sheet_name='Hasil Analisis')
            
            excel_buffer.seek(0)
            st.download_button(
                label="📊 Download sebagai Excel",
                data=excel_buffer.getvalue(),
                file_name=f"produktivitas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        except ImportError:
            pass
        
        # Video Export (link ke file video)
        st.markdown("---")
        st.info("📹 Video hasil analisis tersimpan secara otomatis")
        
        # Summary text
        st.markdown("---")
        summary_text = f"""
        **Laporan Ringkas:**
        
        - Total Karyawan: {len(summary_df)}
        - Produktivitas Rata-rata: {avg_productivity:.1f}%
        - Total Waktu Analisis: {total_time/3600:.1f} jam
        - Waktu Kerja Total: {total_work/3600:.1f} jam
        - Tanggal Analisis: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}
        """
        
        st.text_area("Laporan Ringkas", summary_text, height=150)
        
        copy_btn = st.button("📋 Salin ke Clipboard", use_container_width=True)
        if copy_btn:
            st.success("✅ Sudah dicopy!")

else:
    if not st.session_state.analysis_running:
        st.info("👆 Upload video CCTV di atas untuk mulai analisis")

# Footer
st.markdown("---")
st.markdown(
    "<p style='text-align: center; color: gray;'>"
    "Sistem Analisis Produktivitas Karyawan | Menggunakan AI Vision "
    "</p>",
    unsafe_allow_html=True
)
