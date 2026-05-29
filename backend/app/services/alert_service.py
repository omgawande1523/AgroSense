import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.schema import Alert

logger = logging.getLogger("agrosense.alerts")

# Multilingual Warning Translations
ALERTS_TRANSLATIONS = {
    "Heavy Rainfall": {
        "English": "EMERGENCY: Heavy rainfall expected in {district} over the next 24 hours. Seek safe shelter and avoid low-lying regions.",
        "Hindi": "आपातकालीन: अगले 24 घंटों में {district} में भारी बारिश की संभावना है। सुरक्षित स्थानों पर जाएं और निचले क्षेत्रों से बचें।",
        "Marathi": "आणीबाणी: पुढील २४ तासांत {district} मध्ये मुसळधार पावसाची शक्यता आहे. सुरक्षित ठिकाणी आश्रय घ्या आणि सखल भागात जाणे टाळा।"
    },
    "Drought Warning": {
        "English": "ADVISORY: Severe drought conditions detected in {district}. Optimize crop irrigation schedules and consult crop advisory guides.",
        "Hindi": "सलाह: {district} में गंभीर सूखे की स्थिति देखी गई है। फसल सिंचाई कार्यक्रम में सुधार करें और सलाहकार गाइड से परामर्श लें।",
        "Marathi": "सल्ला: {district} मध्ये तीव्र दुष्काळ सदृश परिस्थिती आढळली आहे. पिकांच्या सिंचन वेळेचे योग्य नियोजन करा आणि सल्लागाराचा सल्ला घ्या।"
    },
    "Flood Warning": {
        "English": "CRITICAL: High flood risk in {district}. Evacuate low-lying areas. Move livestock to elevated elevations immediately.",
        "Hindi": "महत्वपूर्ण: {district} में बाढ़ का उच्च खतरा। निचले इलाकों को खाली करें। पशुओं को तुरंत ऊंचाई पर ले जाएं।",
        "Marathi": "अतिशय महत्त्वाचे: {district} मध्ये पूर येण्याचा धोका जास्त आहे. सखल भाग रिकामा करा. पाळीव प्राण्यांना त्वरित उंचावर हलवा।"
    },
    "Crop Disease Climate conditions": {
        "English": "ALERT: Elevated humidity and temp in {district} increase risk of crop fungal diseases. Inspect cotton/soybean crops.",
        "Hindi": "चेतावनी: {district} में बढ़ी हुई आर्द्रता और तापमान से फसलों में फंगल रोग का खतरा बढ़ गया है। कपास/सोयाबीन की जांच करें।",
        "Marathi": "इशारा: {district} मधील वाढती आर्द्रता आणि तापमान यामुळे पिकांवर बुरशीजन्य रोगांचा प्रादुर्भाव वाढू शकतो. कापूस/सोयाबीन पिकांची पाहणी करा।"
    },
    "Seasonal Advisory": {
        "English": "ADVISORY: Monsoon onset expected. Prepare soil beds for sowing Kharif crop varieties.",
        "Hindi": "सलाह: मानसून की शुरुआत की उम्मीद है। खरीफ फसलों की बुवाई के लिए मिट्टी तैयार करें।",
        "Marathi": "सल्ला: मान्सूनच्या आगमनाची शक्यता आहे. खरीप पिकांच्या पेरणीसाठी शेत जमीन तयार ठेवा।"
    }
}

class AlertService:
    """
    Multilingual alerting engine integrated with Twilio SMS capabilities.
    Dispatches alerts to farmers in English, Hindi, or Marathi, and records them in the database.
    """
    def __init__(self):
        self.account_sid = settings.TWILIO_ACCOUNT_SID
        self.auth_token = settings.TWILIO_AUTH_TOKEN
        self.from_number = settings.TWILIO_PHONE_NUMBER
        
        # In a real environment, we would do:
        # from twilio.rest import Client
        # self.client = Client(self.account_sid, self.auth_token)
        self.client = None
        logger.info("AlertService initialized with simulated/production channels.")

    def send_sms(self, phone_number: str, message: str) -> bool:
        """
        Sends an SMS message using Twilio.
        If credentials are default/mock, falls back to local simulation logging.
        """
        logger.info(f"Dispatching SMS to {phone_number} -> Content: {message}")
        
        # Check if Twilio config is populated with live tokens
        is_mock = self.account_sid == "ACmockaccountsid0000000000000000" or not self.account_sid
        
        if is_mock:
            # Simulation Mode
            logger.info(f"Twilio SMS Sim Success: Sent message to {phone_number}.")
            return True
        else:
            try:
                from twilio.rest import Client
                client = Client(self.account_sid, self.auth_token)
                client.messages.create(
                    body=message,
                    from_=self.from_number,
                    to=phone_number
                )
                logger.info(f"Twilio SMS Sent Success to {phone_number}.")
                return True
            except Exception as e:
                logger.error(f"Failed to dispatch Twilio SMS: {str(e)}")
                return False

    def create_and_send_alert(
        self, 
        db: Session, 
        district_id: int, 
        district_name: str, 
        risk_type: str, 
        phone_number: str, 
        language: str = "English"
    ) -> Alert:
        """
        Translates alert message, dispatches SMS via Twilio, and persists alert history in PostgreSQL.
        """
        # Resolve translated message
        templates = ALERTS_TRANSLATIONS.get(risk_type, ALERTS_TRANSLATIONS["Seasonal Advisory"])
        template = templates.get(language, templates["English"])
        
        # Interpolate variables
        message = template.format(district=district_name)
        
        # Dispatch SMS
        success = self.send_sms(phone_number, message)
        status = "Sent" if success else "Failed"
        
        # Save to DB
        alert_record = Alert(
            district_id=district_id,
            risk_type=risk_type,
            message=message,
            phone_number=phone_number,
            language=language,
            status=status
        )
        
        db.add(alert_record)
        db.commit()
        db.refresh(alert_record)
        
        return alert_record
alert_service = AlertService()
