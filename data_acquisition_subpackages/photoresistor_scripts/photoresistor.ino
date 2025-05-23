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
float omega_l = 0.5;
LowPassFilter filter_resistance_obj(omega_l);
LowPassFilter filter_voltage_obj(omega_l);
bool filter_sensor_value = false;

// Setup variables
float prev_timestamp = 0.0;
float current_timestamp;
unsigned long millis_value;
float resistance_filter_state = 0.0;
float voltage_filter_state = 0.0;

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
  String results;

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
    // If we would like to filter the sensor values
    if (filter_sensor_value){
      // Calculate the difference in timestamps
      dt = current_timestamp - prev_timestamp;
      // Filter the voltage value
      output = filter_voltage_obj.filter_output(voltage_filter_state, voltage);
      // Update the filter state
      voltage_filter_state = voltage_filter_state + filter_voltage_obj.differential_equation(voltage_filter_state, voltage) * dt;
      // Update variable for publishing
      voltage = output;

      // Filter the resistance value
      output = filter_resistance_obj.filter_output(resistance_filter_state, resistance);
      // Update the filter state
      resistance_filter_state = resistance_filter_state + filter_resistance_obj.differential_equation(resistance_filter_state, resistance) * dt;
      // Update variable for publishing
      resistance = output;
    }

    // If voltage is zero, adjust it to our sensor's max values
    // this ensures we never get an "infinite" resistance
    if (voltage == 0) {
      voltage = 0.0049;
      resistance = 337260.0000;
    }

    // Organize results in a string
    results = "v: "+ String(voltage, 4) + ", r: " + String(resistance, 4);
    // Publish the output over serial connection
    Serial.println(results);
  }

  // Update the previous timestamp
  prev_timestamp = current_timestamp;
  // Add delay
  delay(200);
}
