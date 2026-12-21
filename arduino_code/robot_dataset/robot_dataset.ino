// =================================================
// ARDUINO: kendali motor dari Raspberry Pi + ultrasonik
//
// Protokol serial 9600 baud, tiap perintah diakhiri '\n':
//   M,<kiri>,<kanan>  -> kecepatan tiap motor, -255..255
//                        (dipakai skrip perekam dataset)
//   F / B / L / R / S -> perintah lama (node ROS 2 tetap jalan)
//
// Arduino mengirim jarak ultrasonik (cm) tiap 50 ms,
// -1.0 jika tidak terbaca.
//
// Keamanan: perintah M harus datang terus. Kalau 500 ms
// tidak ada perintah M baru, motor otomatis berhenti.
// =================================================

#define TRIG_PIN 12
#define ECHO_PIN 13

// Motor A (KANAN)
const int enA = 9;
const int in1 = 8;
const int in2 = 7;

// Motor B (KIRI)
const int enB = 3;
const int in3 = 5;
const int in4 = 4;

const int kecepatan = 180;              // untuk perintah lama F/B/L/R
const unsigned long WATCHDOG_MS = 500;  // batas waktu perintah M
const unsigned long JEDA_SENSOR_MS = 50;

char buf[32];
byte panjang = 0;

bool modeM = false;
unsigned long waktuPerintahM = 0;
unsigned long waktuSensor = 0;

// =================================
// BACA SENSOR ULTRASONIC
// =================================

float bacaJarak() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  unsigned long durasi = pulseIn(ECHO_PIN, HIGH, 30000);
  if (durasi == 0) {
    return -1.0;
  }
  return durasi * 0.0343 / 2.0;
}

// =================================
// MOTOR
// Arah "maju" mengikuti fungsi maju() di kode lama.
// =================================

void motorA(int pwm) {  // KANAN
  int besar = constrain(abs(pwm), 0, 255);
  if (pwm > 0) {
    digitalWrite(in1, LOW);
    digitalWrite(in2, HIGH);
  } else if (pwm < 0) {
    digitalWrite(in1, HIGH);
    digitalWrite(in2, LOW);
  } else {
    digitalWrite(in1, LOW);
    digitalWrite(in2, LOW);
  }
  analogWrite(enA, besar);
}

void motorB(int pwm) {  // KIRI
  int besar = constrain(abs(pwm), 0, 255);
  if (pwm > 0) {
    digitalWrite(in3, HIGH);
    digitalWrite(in4, LOW);
  } else if (pwm < 0) {
    digitalWrite(in3, LOW);
    digitalWrite(in4, HIGH);
  } else {
    digitalWrite(in3, LOW);
    digitalWrite(in4, LOW);
  }
  analogWrite(enB, besar);
}

void setMotor(int kiri, int kanan) {
  motorB(kiri);
  motorA(kanan);
}

void berhenti() {
  setMotor(0, 0);
}

// =================================
// TERIMA PERINTAH DARI RASPBERRY PI
// =================================

void prosesBaris(char *s) {
  // Format baru: M,<kiri>,<kanan>
  if (s[0] == 'M' && s[1] == ',') {
    char *p = s + 2;
    int kiri = atoi(p);
    p = strchr(p, ',');
    if (p == NULL) {
      return;
    }
    int kanan = atoi(p + 1);
    setMotor(constrain(kiri, -255, 255), constrain(kanan, -255, 255));
    modeM = true;
    waktuPerintahM = millis();
    return;
  }

  // Format lama: satu huruf (sama persis dengan kode sebelumnya)
  if (s[1] != '\0') {
    return;
  }
  modeM = false;
  switch (s[0]) {
    case 'F': setMotor(kecepatan, kecepatan);   break;  // maju()
    case 'B': setMotor(-kecepatan, -kecepatan); break;  // mundur()
    case 'R': setMotor(-kecepatan, kecepatan);  break;  // belokKanan() lama
    case 'L': setMotor(kecepatan, -kecepatan);  break;  // belokKiri() lama
    case 'S': berhenti();                       break;
  }
}

void terimaPerintah() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (panjang > 0) {
        buf[panjang] = '\0';
        prosesBaris(buf);
        panjang = 0;
      }
    } else if (panjang < sizeof(buf) - 1) {
      buf[panjang++] = c;
    } else {
      panjang = 0;  // baris terlalu panjang, buang
    }
  }
}

// =================================
// SETUP
// =================================

void setup() {
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  pinMode(enA, OUTPUT);
  pinMode(enB, OUTPUT);
  pinMode(in1, OUTPUT);
  pinMode(in2, OUTPUT);
  pinMode(in3, OUTPUT);
  pinMode(in4, OUTPUT);

  Serial.begin(9600);
  berhenti();
}

// =================================
// LOOP
// =================================

void loop() {
  terimaPerintah();

  // Watchdog: Pi berhenti mengirim perintah M -> motor berhenti
  if (modeM && millis() - waktuPerintahM > WATCHDOG_MS) {
    berhenti();
    modeM = false;
  }

  unsigned long sekarang = millis();
  if (sekarang - waktuSensor >= JEDA_SENSOR_MS) {
    waktuSensor = sekarang;
    float jarak = bacaJarak();
    Serial.println(jarak, 1);
  }
}