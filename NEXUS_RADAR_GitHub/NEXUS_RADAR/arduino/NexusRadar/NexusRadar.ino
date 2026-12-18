#include <Servo.h>
#include <stdlib.h>
#include <string.h>

const uint8_t TRIG_PIN = 10, ECHO_PIN = 11, SERVO_PIN = 9;
// Adapter ces limites au montage avant le premier essai.
const int MECHANICAL_MIN = 0, MECHANICAL_MAX = 180;
Servo motor;
int lowAngle = MECHANICAL_MIN, highAngle = MECHANICAL_MAX;
int angleNow = lowAngle, direction = 1;
unsigned long stepMs = 80, movedAt = 0, lastPing = 0, number = 0;
bool running = false, waiting = false;
char lineBuffer[96];
uint8_t used = 0;

void reply(const char *kind, const char *value) {
  Serial.print(F("NXR1,")); Serial.print(kind); Serial.print(','); Serial.println(value);
}
void moveTo(int a) {
  angleNow = constrain(a, MECHANICAL_MIN, MECHANICAL_MAX);
  motor.write(angleNow);
  movedAt = millis();
  waiting = true;
}
bool integerArg(const char *s, long &v) {
  if (!s || !*s) return false;
  char *end;
  v = strtol(s, &end, 10);
  return *end == '\0';
}
void handleLine(char *line) {
  char *version = strtok(line, ",");
  char *op = strtok(NULL, ",");
  if (!version || strcmp(version,"NXR1") || !op) { reply("ERR","FORMAT"); return; }
  char *a = strtok(NULL, ","), *b = strtok(NULL, ","), *extra = strtok(NULL, ",");
  long x, y;
  if (!strcmp(op,"PING") && !a) reply("PONG","OK");
  else if (!strcmp(op,"STATUS") && !a) {
    Serial.print(F("NXR1,STATUS,"));
    Serial.print(running ? F("RUN") : F("STOP"));
    Serial.print(','); Serial.print(angleNow);
    Serial.print(','); Serial.print(lowAngle);
    Serial.print(','); Serial.print(highAngle);
    Serial.print(','); Serial.println(stepMs);
  } else if (!strcmp(op,"START") && !a) {
    running = true; moveTo(angleNow); reply("ACK","START");
  } else if (!strcmp(op,"STOP") && !a) {
    running = false; waiting = false; reply("ACK","STOP");
  } else if (!strcmp(op,"RESET") && !a) {
    direction = 1; moveTo(lowAngle); reply("ACK","RESET");
  } else if (!strcmp(op,"SET_ANGLE_RANGE") && !extra && integerArg(a,x) && integerArg(b,y)
             && x >= MECHANICAL_MIN && y <= MECHANICAL_MAX && x < y) {
    lowAngle = x; highAngle = y;
    moveTo(constrain(angleNow,lowAngle,highAngle)); reply("ACK","SET_ANGLE_RANGE");
  } else if (!strcmp(op,"SET_SPEED") && !b && integerArg(a,x) && x >= 20 && x <= 1000) {
    stepMs = x; reply("ACK","SET_SPEED");
  } else reply("ERR","COMMAND");
}
void setup() {
  pinMode(TRIG_PIN,OUTPUT); digitalWrite(TRIG_PIN,LOW);
  pinMode(ECHO_PIN,INPUT);
  Serial.begin(115200);
  motor.attach(SERVO_PIN);
  moveTo(lowAngle);
  reply("READY","OK");
}
void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      lineBuffer[used] = '\0';
      if (used) handleLine(lineBuffer);
      used = 0;
    } else if (c != '\r') {
      if (used < sizeof(lineBuffer)-1) lineBuffer[used++] = c;
      else { used = 0; reply("ERR","LENGTH"); }
    }
  }
  unsigned long t = millis();
  // Au moins 60 ms entre impulsions pour limiter les échos du cycle précédent.
  if (!running || !waiting || t-movedAt < stepMs || t-lastPing < 60) return;
  digitalWrite(TRIG_PIN,LOW); delayMicroseconds(2);
  digitalWrite(TRIG_PIN,HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN,LOW);
  lastPing = t;
  unsigned long duration = pulseIn(ECHO_PIN,HIGH,25000UL);
  long mm = (duration * 343UL + 1000UL) / 2000UL;
  const char *status = duration == 0 ? "NO_ECHO" : (mm < 20 || mm > 4000 ? "RANGE" : "OK");
  Serial.print(F("NXR1,MEAS,")); Serial.print(number++);
  Serial.print(','); Serial.print(angleNow);
  Serial.print(','); Serial.print(!strcmp(status,"OK") ? mm : -1);
  Serial.print(','); Serial.println(status);
  if (angleNow >= highAngle) direction = -1;
  if (angleNow <= lowAngle) direction = 1;
  moveTo(constrain(angleNow+direction,lowAngle,highAngle));
}
