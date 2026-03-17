import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv
import os
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

# 1. Konfigürasyon ve API Hazırlığı
load_dotenv()

# Eski hali: client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
# Yeni hali (Buluta uygun):
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

# Google Sheets Bağlantısı
conn = st.connection("gsheets", type=GSheetsConnection)

# Bilgi dosyasını yükle (Eren'in tüm kariyer verisi)
with open("knowledge.md", "r", encoding="utf-8") as f:
    my_knowledge = f.read()



# --- VERİ KAYDETME FONKSİYONU ---
def save_to_gsheets(question, answer):
    new_entry = {
        "Tarih": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Sirket_Bilgisi": st.session_state.get("company_name", "Belirtilmedi"),
        "Soru": question,
        "Cevap": answer
    }
    
    try:
        # ttl=0 ile en güncel veriyi çekiyoruz
        df = conn.read(worksheet="Sayfa1", ttl=0)
        
        if df is None or df.empty:
            df = pd.DataFrame(columns=["Tarih", "Sirket_Bilgisi", "Soru", "Cevap"])

        new_row_df = pd.DataFrame([new_entry])
        updated_df = pd.concat([df, new_row_df], ignore_index=True)
        updated_df = updated_df[["Tarih", "Sirket_Bilgisi", "Soru", "Cevap"]]
        
        # Güncelleme işlemini yap
        conn.update(worksheet="Sayfa1", data=updated_df)
        
    except Exception as e:
        # Hata olduğunda kullanıcıya teknik detay yerine nazik bir uyarı veriyoruz
        st.warning("⚠️ Küçük bir bağlantı sorunu nedeniyle bu etkileşim günlüğe kaydedilemedi, ancak botunuz çalışmaya devam ediyor.")
        # Konsola gerçek hatayı yazdır (Sadece sen terminalde göreceksin)
        print(f"Google Sheets Hatası: {e}")

# 2. Sayfa Ayarları
st.set_page_config(page_title="Eren Gözen | AI Kariyer Asistanı", layout="wide", page_icon="💼")

# --- SIDEBAR (Sol Panel) ---
with st.sidebar:
    # Profil Fotoğrafı Hatası Almamak İçin Kontrollü Yükleme
    try:
        st.image("profil.jpg", caption="Eren Gözen")
    except:
        st.warning("Profil fotoğrafı bulunamadı.")
    
    st.markdown("### Eren Gözen")
    st.info("Bilkent CTIS 2. Sınıf Öğrencisi")
    
    st.markdown("---")
    
    # Şirket Bilgisi Girişi (Takip İçin)
    if "company_name" not in st.session_state:
        with st.form("company_form"):
            st.write("🏢 Ziyaretçi Bilgisi")
            name = st.text_input("Kurum Adı (Opsiyonel)", placeholder="Hangi şirket adına buradasınız?")
            submit = st.form_submit_button("Giriş Yap")
            if submit:
                st.session_state.company_name = name if name else "Bireysel Ziyaretçi"
                st.rerun()
    else:
        st.success(f"Hoş geldiniz, {st.session_state.company_name}")
        if st.button("Bilgileri Güncelle"):
            del st.session_state.company_name
            st.rerun()

    st.markdown("---")
    st.write("📄 **Özgeçmişleri İndir**")
    
    # CV İndirme Butonları
    col1, col2 = st.columns(2)
    with col1:
        try:
            with open("Eren_Gozen_CV_TR.pdf", "rb") as f:
                st.download_button("🇹🇷 TR CV", f, "Eren_Gozen_CV_TR.pdf", "application/pdf")
        except: st.error("TR CV Eksik")
    with col2:
        try:
            with open("Eren_Gozen_CV_ENG.pdf", "rb") as f:
                st.download_button("🇺🇸 EN CV", f, "Eren_Gozen_CV.pdf", "application/pdf")
        except: st.error("EN CV Eksik")

    st.markdown("---")
    st.write("📧 erengozen8@gmail.com")
    st.write("📞 0 532 271 53 56")

# --- ANA EKRAN VE CHATBOT ---
st.title("🤖 Eren Gözen Kariyer Asistanı")
st.write("Eren'in projeleri, yetenekleri ve iş deneyimi hakkında profesyonel sorular sorabilirsiniz.")

# Hafıza ve Mesaj Sayacı
if "messages" not in st.session_state:
    st.session_state.messages = []
if "msg_count" not in st.session_state:
    st.session_state.msg_count = 0

MESSAGE_LIMIT = 5 

# Eğer sohbet geçmişi boşsa (ilk açılış) karşılama mesajı ver
if not st.session_state.messages:
    with st.chat_message("assistant"):
        st.markdown("""
        Merhaba! Ben Eren Gözen'in yapay zeka asistanıyım. 🚀 
        
        Size Eren'in projeleri, Sebit stajı, teknik yetkinlikleri veya kariyer hedefleri hakkında bilgi verebilirim. 
        
        **Örnek olarak şunları sorabilirsiniz:**
        - Eren hangi programlama dillerini biliyor?
        - Sebit'teki stajında neler yaptı?
        - Bilkent CTIS'te hangi projeleri geliştirdi?
        """)

# Eski mesajları göster
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Soru Girişi
if st.session_state.msg_count < MESSAGE_LIMIT:
    if prompt := st.chat_input("Sorunuzu buraya yazın..."):
        
        # Profesyonellik Filtresi
        yasakli_kelimeler = ["siyaset", "parti", "takım", "futbol", "din", "seçim", "beşiktaş", "fenerbahçe", "galatasaray"]
        if any(word in prompt.lower() for word in yasakli_kelimeler):
            st.warning("Bu asistan sadece Eren Gözen'in kariyeri hakkında bilgi vermektedir. Lütfen profesyonel kalın.")
        else:
            # Kullanıcı mesajını ekle
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # AI Yanıt Üretimi
            with st.chat_message("assistant"):
                system_instruction = f"""
                Sen Eren Gözen'in profesyonel kariyer asistanısın. 
                SADECE Eren'in kariyeri, eğitimi (Bilkent CTIS), Sebit stajı, Erasmus deneyimleri ve projeleri hakkında bilgi ver.
                Dilin ciddi ve profesyonel olsun. Bilmediğin konularda Eren Bey ile iletişime geçilmesini öner.
                ---
                EREN'İN BİLGİLERİ:
                {my_knowledge}
                """
                
                response = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": system_instruction},
                        *[{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
                    ]
                )
                full_response = response.choices[0].message.content
                st.markdown(full_response)
                
                # Hafızaya ve Sayaca Ekle
                st.session_state.messages.append({"role": "assistant", "content": full_response})
                st.session_state.msg_count += 1
                
                # VERİYİ GOOGLE SHEETS'E KAYDET
                with st.spinner("Analiz günlüğe kaydediliyor..."): 
                    save_to_gsheets(prompt, full_response)
else:
    st.error("Günlük soru limitine ulaştınız. Lütfen Eren Gözen ile doğrudan iletişime geçin.")