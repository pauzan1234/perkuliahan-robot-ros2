
#define TRIG_PIN 12
#define ECHO_PIN 13

// Motor A (KANAN)
int enA = 9;
int in1 = 8;
int in2 = 7;

// Motor B (KIRI)
int enB = 3;
int in3 = 5;
int in4 = 4;

int kecepatan = 180;

// =================================
// BACA SENSOR ULTRASONIC
// =================================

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

  return durasi * 0.0343 / 2.0;
}

// =================================
// MOTOR
// =================================

void maju() {

  digitalWrite(in1, LOW);
  digitalWrite(in2, HIGH);

  digitalWrite(in3, HIGH);
  digitalWrite(in4, LOW);
}

void mundur() {

  digitalWrite(in1, HIGH);
  digitalWrite(in2, LOW);

  digitalWrite(in3, LOW);
  digitalWrite(in4, HIGH);
}

void belokKanan() {

  digitalWrite(in1, LOW);
  digitalWrite(in2, HIGH);

  digitalWrite(in3, LOW);
  digitalWrite(in4, HIGH);
}

void belokKiri() {

  digitalWrite(in1, HIGH);
  digitalWrite(in2, LOW);

  digitalWrite(in3, HIGH);
  digitalWrite(in4, LOW);
}

void berhenti() {

  digitalWrite(in1, LOW);
  digitalWrite(in2, LOW);

  digitalWrite(in3, LOW);
  digitalWrite(in4, LOW);
}

// =================================
// TERIMA PERINTAH ROS 2
// =================================

void terimaPerintah() {

  if (Serial.available() > 0) {

    char perintah = Serial.read();

    switch (perintah) {

      case 'F':
        maju();
        break;

      case 'B':
        mundur();
        break;

      case 'R':
        belokKanan();
        break;

      case 'L':
        belokKiri();
        break;

      case 'S':
        berhenti();
        break;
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

  analogWrite(enA, kecepatan);
  analogWrite(enB, kecepatan);

  Serial.begin(9600);

  berhenti();
}

// =================================
// LOOP
// =================================

void loop() {

  // Baca sensor
  float jarak = bacaJarak();

  // Kirim data ke Raspberry Pi
  Serial.println(jarak, 1);

  // Terima perintah dari Raspberry Pi
  terimaPerintah();

  delay(50);
}
