# Charizard Client Application

Welcome to the client application for the Charizard carbon estimation service. This web app leverages the carbon estimation service to create a lightweight personal carbon footprint tracker. Users can log events, see their carbon analytic statistics, and get suggestions on how to improve their consumption habits, all via the exposed API endpoints from the Charizard carbon estimation service. 

![Homepage](resources/homepage.png)

## Technologies Used

1. The backend consists of a Flask server
2. The frontend uses HTML, CSS, and Bootstrap
3. The Python `requests` library is used to make API calls to the main service

## Running the Service

0. (Optionally) Create a Python virtual environment with `python -m venv venv` and activate it with `source venv/bin/activate`.
1. Install necessary requirments via `pip3 install -r requirements.txt`.
2. Ensure that the Charizard service is running locally on your machine on port 8080.
3. Run the client app via `python3 server.py`.

## Multiple Client Instances

This client web app is designed such that you can estbalish multiple client instances simultaneously. 

- In order to run two client services, the `find_free_port` function searches for an open port starting at port 5000, which is the default. This removes the dependency of the client on a specific port, allowing multiple clients to coexist.
- The server is able to tell the clients apart via the `user_id` and API key that is passed to each client instance upon startup (via an invokation of the register endpoint). On all requests, the service expects a matching `(user_id, API_key)` pair to be passed. Since each individual client will call register, each one will have a distinct `(user_id, API_key)` pair which it will pass along on all of it's requests. This allows the server to easily tell distinct clients apart.
- Test this out yourself! Open two terminal windos and run `python3 server.py` in both of them. You should see them be hosted on different ports, and all analytics data/transportation logs should be distinct and separate. 

## End-to-End Testing

- This client code also includes a small testing suite used for End-to-End testing on our service. This test suite is located within `tests/client_e2e.py` and can be run as follows:
	1. Ensure that one instance of a client is running in a separate terminal. Take note of the address it's running on (e.g. `http://localhost:5001`). 
	2. In a new terminal window, navigate into the `tests` directory and run `python3 client_e2e.py <client_address>` where `<client_address>` is full address that the client you just started is running on.

![Homepage](resources/test_output.png)

The tests are comprised of the following:

1. `TEST 1` is checking the status of the homepage and the registration endpoint. Each time a client instance is created, it automatically calls the registration endpoint to retrieve it's own `user_id` and `API_key`. This test retrieves the HTML of the webpage and checks to see if the error message "The app was unable to register with the Charizard service..." which will only appear if either the `user_id` or `API_key` is None. If that message is there, it means the registration failed and the test will report it as such. 
2. `TEST 2` is checking the success of an attempted POST request made to the transit endpoint. The test does so by querying the `add-client` endpoint exposed by the Flask backend with a dummy body in order to construct a transportation event. Upon successful creation of this transportation event, the client should return back to the homepage and render that event as well as some analytics related to the event via a call to the analytics endpoint. Thus, the test then checks for the existence of those analytics and transportation event. If the expected text is not rendered, that means the POST transit endpoint failed or the GET analytics endpoint failed, and an appropriate error will be returned.
3. `TEST 3` is checking the success of the suggestions endpoint. Similarly to the analytics endpoint, the suggestions endpoint is only invoked when a valid transportation event has been created. Thus, by invoking it last, after `TEST 2`, we've already guaranteed that a transportation event has been created. Thus, this test simply loads the homepage and checks for the presence of the `Suggestions` section. If it's present, that means the suggestions endpoint successfully returned a suggestion. Otherwise, the test fails and prints an appropriate error message.

## Using Charizard API in Your Own Applications

- If you're a developer looking for a user friendly Carbon Estimation Service, look no further than the Charizard API! Using it is incredibly simple--there are just a few subtleties you need to keep in mind.

	1. Before anything else, you must call the `POST /users/register` endpoint. As mentioned above, this registers you as a client and returns to you a `user_id` and `API_key` which must be accompanied in any requests you make following this. 
		- __DO NOT LOSE EITHER OF THESE!__ 
		- If you lose your `user_id` or `API_key` you will not be able to get them back. Once you register and receive them in the response body, store them securely and persitently so you do not have to register again.
	2. Now that you have registered, you are free to use any of the remaining endpoints as you see fit. Most of them require you pass your `user_id` as a query parameter and your `API_key` as a header value under the `X-API-Key` header key. Consult the [documentation](https://github.com/kyra-rk/charizard) for more detailed information about what routes you can invoke and what each route requires.
	3. That's all! Enjoy using the Charizard API for any and all carbon estimation purposes! 

