# Squirrel

A quantitative research and stock price prediction web application
that uses the last five minutes of market microstructure data to
predict the direction of a stock's price over the next five minutes.
Powered by Model A, a multilayer perceptron trained on historical
market data obtained through the Alpaca API.

[Live Link](https://seer-web-woad.vercel.app/)

<!-- Squirrel Logo -->


### Functionality

Squirrel allows a user to -

- Enter a stock ticker and request a prediction.
- Retrieve recent market quotes and trades through the Alpaca API.
- Predict whether a stock's price will move UP or DOWN over the next five minutes.
- View the estimated probability associated with each prediction.
- Explore the research and mathematical concepts behind Model A.
- Understand market microstructure through interactive visualizations.
- Learn about the model's architecture, training, testing, and historical performance.
- Explore the academic papers that influenced the development of Model A.


### Demo

1. Homepage

<!-- GIF -->


2. Stock Price Prediction

<!-- GIF -->


3. Research and Model Selection

<!-- GIF -->


4. Market Microstructure and Feature Engineering

<!-- GIF -->


5. Neural Network Architecture

<!-- GIF -->


6. Model Training and Testing

<!-- GIF -->


7. Interactive Visualizations

<!-- GIF -->


### Quantitative Research

Model A investigates whether market microstructure data contains
predictive information about short-term stock price movements.

The model uses four features calculated from historical quotes
and trades:

- Queue Imbalance
- Signed Trade-Volume Imbalance
- Relative Bid-Ask Spread
- Midpoint Returns

Five consecutive one-minute observations produce 20 numerical
inputs for a multilayer perceptron with eight hidden neurons
and one output neuron.

The model returns the predicted direction and estimated probability
of a stock's price movement over the next five minutes.


### Research Papers

- [The Price Impact of Order Book Events](https://arxiv.org/abs/1011.6402)

- [Deep Learning Modelling of the Limit Order Book: A Comparative Perspective](https://arxiv.org/abs/2007.07319)

- [Queue Imbalance as a One-Tick-Ahead Price Predictor in a Limit Order Book](https://arxiv.org/abs/1512.03492)

- [Inferring Trade Direction from Intraday Data](https://doi.org/10.1111/j.1540-6261.1991.tb02683.x)

- [DeepLOB: Deep Convolutional Neural Networks for Limit Order Books](https://arxiv.org/abs/1808.03668)


### System Design

```mermaid
flowchart TD
    A[Alpaca Market Data API]

    subgraph Training[Offline Model Training]
        B[Historical Quotes and Trades]
        C[Feature Engineering]
        D[Preprocessing and Labeling]
        E[MLP Training - PyTorch]
        F[Trained Weights and Scaler]
        G[Historical Validation and Replay]

        B --> C --> D --> E --> F
        F --> G
    end

    subgraph Inference[Live Prediction]
        H[Recent Quotes and Trades]
        I[Feature Engineering]
        J[Normalization]
        K[Model A - NumPy Inference]
        L[Direction and Probability]

        H --> I --> J --> K --> L
    end

    A --> B
    A --> H

    F -. Saved Scaler .-> J
    F -. Frozen Weights .-> K

    M[FastAPI Backend]
    N[Squirrel Frontend]
    O[User]

    O -->|Stock Ticker| N
    N -->|Prediction Request| M
    M -->|Fetch Market Data| A
    L --> M
    M -->|JSON Response| N
    N -->|Display Prediction| O
```

- Alpaca API provides historical and recent market quotes and trades.
- The Python backend processes market events and calculates
  microstructure features.
- The feature vector is normalized using the saved training scaler.
- Model A performs inference using its trained neural network weights.
- FastAPI returns the predicted direction and estimated probability.
- The frontend displays the prediction and provides an interactive
  research tutorial.


### Technologies Used

- HTML
- CSS
- JavaScript
- Python
- FastAPI
- NumPy
- PyTorch (Model Training)
- Scikit-learn (Data Preprocessing)
- Alpaca Market Data API
- Uvicorn
- UV
- Vercel


### How to Run Locally

Step 1 - Clone the repository in a new directory:

```bash
git clone https://github.com/sarthak-wadhawan/squirrel.git
cd squirrel
```

Step 2 - Install dependencies:

```bash
uv sync
```

Step 3 - Create a .env file in the root directory with the
following information:

```env
# Alpaca API
APCA_API_KEY_ID=
APCA_API_SECRET_KEY=
```

Step 4 - Load the environment variables:

```bash
set -a
source .env
set +a
```

Step 5 - Run the application locally:

```bash
uv run python -m uvicorn app:app --reload
```

Open http://localhost:8000


### Testing

Run the automated regression tests:

```bash
uv run --group test python -m unittest discover -s tests -v
```

The tests cover:

- Feature calculation
- Model prediction parity
- Data leakage prevention
- Alpaca API integration using mocked responses
- API endpoints
- Credential handling


### Disclaimer

Squirrel is a quantitative research project. Predictions are
experimental and are not financial advice.