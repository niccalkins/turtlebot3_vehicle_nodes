// Define the low pass filter class
class LowPassFilter {
  // This class is used to filter the photoresistor resistance

  private:
    float omega_l;

  public:
    LowPassFilter(float omega_l){
      // This is the constructor of the class
      this->omega_l = omega_l; // Filter parameter
    }
  
    float differential_equation(float z, float y){
      return omega_l*(y-z);
    }

    float filter_output(float z, float y){
      return z;
    }
};

// Declare pins
int analog_pin = A0;
// Setup low pass filter
float omega_l = 0.05;
LowPassFilter filter_obj(omega_l);
// Setup variables
float prev_timestamp = 0.0;
float current_timestamp;
unsigned long millis_value;
float z = 0.0;

void setup() {
  // put your setup code here, to run once:
  pinMode(analog_pin, INPUT);
  Serial.begin(9600);
}

void loop() {
  // put your main code here, to run repeatedly:
  float voltage;
  float resistance;
  float current;
  int output;
  float dt;

  // Current analog voltage will be read
  voltage = analogRead(analog_pin) * (5.0/ 1023.0);
  // Get the current timestamp
  millis_value = millis();
  current_timestamp = millis_value/1000;
  // Calculate the current
  current = voltage / 330; // 330 ohm resistor
  // Calculate the photoresistor resistance
  resistance = (5 - voltage)/current;

  // If we have a previous timestamp to reference
  if (prev_timestamp != 0.0){
    // Calculate the difference in timestamps
    dt = current_timestamp - prev_timestamp;
    // Filter the resistance value
    output = filter_obj.filter_output(z, resistance);
    // Update the filter state
    z = z + filter_obj.differential_equation(z, resistance) * dt;
    // Publish the output over serial connection
    Serial.println(resistance, 4);
  }

  // Update the previous timestamp
  prev_timestamp = current_timestamp;
  // Add delay
  delay(200);
}
