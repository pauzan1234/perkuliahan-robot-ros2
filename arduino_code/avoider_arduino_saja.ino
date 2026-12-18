
// ======================================
// ROBOT PENGHINDAR PENGHALANG
// Arduino Nano / Uno + HC-SR04 + L298N
// ======================================

// SENSOR ULTRASONIK
#define TRIG_PIN 12
#define ECHO_PIN 13

// MOTOR A (KANAN)
int enA = 9;
int in1 = 8;
int in2 = 7;

// MOTOR B (KIRI)
int enB = 3;
int in3 = 5;
int in4 = 4;

// PARAMETER ROBOT
int batasJarak = 25;  // cm
int kecepatan = 180;

// ======================================
// FUNGSI BACA JARAK
// ======================================

float bacaJarak() {

  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);

  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  unsigned long durasi =
    pulseIn(ECHO_PIN, HIGH, 30000);

  if (durasi == 0) {
    return -1.0;
  }

  float jarak = durasi * 0.0343 / 2.0;

  return jarak;
}

// ======================================
// FUNGSI MOTOR
// ======================================

void maju() {

  digitalWrite(in1, LOW);
  digitalWrite(in2, HIGH);

  digitalWrite(in3, HIGH);
  digitalWrite(in4, LOW);

  analogWrite(enA, kecepatan);
  analogWrite(enB, kecepatan);
}

void mundur() {

  digitalWrite(in1, HIGH);
  digitalWrite(in2, LOW);

  digitalWrite(in3, LOW);
  digitalWrite(in4, HIGH);

  analogWrite(enA, kecepatan);
  analogWrite(enB, kecepatan);
}

void belokKanan() {

  digitalWrite(in1, LOW);
  digitalWrite(in2, HIGH);

  digitalWrite(in3, LOW);
  digitalWrite(in4, HIGH);

  analogWrite(enA, kecepatan);
  analogWrite(enB, kecepatan);
}

void belokKiri() {

  digitalWrite(in1, HIGH);
  digitalWrite(in2, LOW);

  digitalWrite(in3, HIGH);
  digitalWrite(in4, LOW);

  analogWrite(enA, kecepatan);
  analogWrite(enB, kecepatan);
}

void berhenti() {

  digitalWrite(in1, LOW);
  digitalWrite(in2, LOW);

  digitalWrite(in3, LOW);
  digitalWrite(in4, LOW);
}

// ======================================
// SETUP
// ======================================

void setup() {

  // Pin sensor
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  // Pin motor
  pinMode(enA, OUTPUT);
  pinMode(enB, OUTPUT);

  pinMode(in1, OUTPUT);
  pinMode(in2, OUTPUT);
  pinMode(in3, OUTPUT);
  pinMode(in4, OUTPUT);

  // Kecepatan motor
  analogWrite(enA, kecepatan);
  analogWrite(enB, kecepatan);

  // Komunikasi serial
  Serial.begin(9600);

  berhenti();

  delay(1000);

  Serial.println("Robot Obstacle Avoidance Aktif");
}

// ======================================
// LOOP UTAMA
// ======================================

void loop() {

  float jarak = bacaJarak();

  Serial.print("Jarak: ");
  Serial.print(jarak);
  Serial.println(" cm");

  // Jika sensor tidak membaca objek
  if (jarak < 0) {

    berhenti();

    Serial.println("Sensor tidak mendeteksi objek");

    delay(100);

    return;
  }

  // Jika jarak aman
  if (jarak > batasJarak) {

    Serial.println("JALAN - Maju");

    maju();

  }

  // Jika terdapat penghalang
  else {

    Serial.println("HALANGAN TERDETEKSI!");

    // 1. Berhenti
    berhenti();
    delay(300);

    // 2. Mundur
    Serial.println("Mundur");

    mundur();
    delay(500);

    // 3. Berhenti sebentar
    berhenti();
    delay(200);

    // 4. Belok kanan
    Serial.println("Belok kanan");

    belokKanan();
    delay(600);

    // 5. Berhenti
    berhenti();
    delay(200);
  }

  delay(100);
}
