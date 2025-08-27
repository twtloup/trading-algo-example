

I am working on a backtest for a trading strategy on the DAX index and I need your help running the backtest using the below strategy called the Kraut Gap DAX trading strategy. 

It is very important that we use only actual market data. I will download this from a reliable source on the internet and add this to the Data folder. I will add both Bid and Ask price data which needs to be used correctly within the back test as well. I will begin by adding only three months of data, we can move onto testing more data once we correctly developed the code. 

I need you to create the backtest using the csv files that I upload. Present back all the data on the trade execution so that I can analyse it myself and specifically state the current day opening price, previous day closing price, gap size, entry price, target exit price, stop loss limit, actual exit price, and any other important fields as you see fit. Note as well, in order to execute a trade we need both the current day and previous day's data.

Alongside the individual trade data, I want you to create charts and a summary of key metrics including share ratio, win rate, PnL etc.

Feel free to ask me questions as you run the backtest. I cannot stress how important it is that we begin by running the backtests exactly as per the strategy parameters.

////// KRAUT GAP DAX Trading Strategy //////

The DAX market hours run from 9AM-5.30PM Local time, this means that the market hours run from 8AM-4.30PM GMT. These hours need to be respected when running the backtests.

For occasions where there is a 11 point gap or more on the DAX in either direction between the entry and exit prices. There must be at least a 15 point gap between closing price of one day and the open price of another day for the trade to be triggered based on the below rules. The Dax trading hours are 8am-5.30pm GMT

Trading is based in the opposite direction to the gap (e.g. Day1 close = 50, Day2 open = 80 THEN trade is short direction)

	- For a short trade, entry is two points below the low of the first 5 minute candle of the day's trading (in above example if the low of the first 5 minute candle was 75, the entry point would be set at 73)
	- For a long trade, entry point is two points above the high of the first 5 minute candle 
	- For back testing purposes entry points must be governed by the ASK prices
	
Exit point is two points before the gap has fully closed (in example above this would be 52, the GAP we're trading is 73-52 = 21 points). For back testing, exit points must be governed by BID prices

Stop loss is always set at 52 points above/below the entry point in the opposite direction to the trade (in the above example we're trading in a short direction, so the stop loss is set 52 points above the entry, 73+52 = 125)

11am GMT rule

At 11am UK time there are a number of possibilities:

	1. The trade has been closed with a profit
	2. The trade has been closed with a loss
	3. The trade has not yet been triggered
	4. The trade is open and is in profit 
	5. The trade is open and is in loss 

To scenarios 1 and 2 there is nothing to do; however the following rules govern scenarios 3-5:

	- Scenario 3 - Rule 1 - Change the stop loss from 52 points to 22 points 
	- Scenario 4 
		○ Rule 2 - If position is in 10 points profit or more. Tighten the stop loss to 50% of that profit so if current profit sitting at 12 points above/below the entry then stop loss moved to 6 points above/below the entry 
		○ Rule 3 - If the position is in 9 points of profit or less. Tighten the stop loss from 52 to 22 points
		
	- Scenario 5 
		○ Rule 4 - If position is making a loss but current loss is less than 22 points. Tighten the stop loss from 52 to 22 points
		○ Rule 5 -  If position is making a loss of more than 22 points. Tighten the stop loss to the high/low of the first 5 minute candle after 11am UK time 

