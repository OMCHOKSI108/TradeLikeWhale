//+------------------------------------------------------------------+
//|                                          TrendlineBreaks_EA.mq5  |
//|  Expert Advisor port of "Trendlines with Breaks [LuxAlgo]"       |
//|  Original © LuxAlgo – CC BY-NC-SA 4.0                            |
//|  https://creativecommons.org/licenses/by-nc-sa/4.0/              |
//|  Non-commercial use only; derivatives must keep this license.    |
//+------------------------------------------------------------------+
#property copyright "Port of LuxAlgo Trendlines with Breaks (CC BY-NC-SA 4.0)"
#property version   "1.00"

#include <Trade/Trade.mqh>

//==================================================================//
//                 >>>  EDIT YOUR SETTINGS HERE  <<<                 //
//==================================================================//
enum ENUM_SLOPE_METHOD { SLOPE_ATR = 0, SLOPE_STDEV = 1, SLOPE_LINREG = 2 };
enum ENUM_LOT_MODE     { LOT_FIXED = 0, LOT_RISK_PERCENT = 1 };

input group "=== Trendline (same as LuxAlgo) ==="
input int               InpLength        = 14;          // Swing Detection Lookback
input double            InpSlopeMult     = 1.0;         // Slope multiplier
input ENUM_SLOPE_METHOD InpSlopeMethod   = SLOPE_ATR;   // Slope Calculation Method

input group "=== Stop Loss ==="
input double            InpSL_Points     = 10;          // Stop-loss distance (points)
input double            InpTP_Points     = 12;          // Take-profit distance (points)

input group "=== Position Size ==="
input ENUM_LOT_MODE     InpLotMode       = LOT_FIXED;   // Lot mode
input double            InpFixedLot      = 0.01;        // Fixed lot
input double            InpRiskPercent   = 1.0;         // Risk % of balance per trade

input group "=== Trade Management ==="
input bool              InpAllowBuy        = true;      // Trade upward breaks (BUY)
input bool              InpAllowSell       = true;      // Trade downward breaks (SELL)
input int               InpMaxSpreadPts    = 0;         // Max spread in points (0 = off)
input int               InpSlippagePts     = 20;        // Max slippage (points)
input ulong             InpMagic           = 85100;     // Magic number
input int               InpCalcBars        = 1000;      // Bars used for calculation

input group "=== Visuals ==="
input bool              InpDrawLines     = true;        // Draw live trendlines
input color             InpUpColor       = clrTeal;     // Line from swing highs
input color             InpDnColor       = clrRed;      // Line from swing lows
//==================================================================//

CTrade   trade;
datetime lastBarTime = 0;
string   PFX         = "TLB_EA_";

struct TLState
{
   int      signal;      // 1 = upward break (buy), -1 = downward break (sell), 0 = none
   bool     hasUp, hasDn;
   datetime upT1, upT2, dnT1, dnT2;
   double   upP1, upP2, dnP1, dnP2;
};

//+------------------------------------------------------------------+
int OnInit()
{
   if(InpLength < 2 || InpSL_Points <= 0 || InpTP_Points <= 0) return INIT_PARAMETERS_INCORRECT;
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePts);
   trade.SetTypeFillingBySymbol(_Symbol);
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   ObjectsDeleteAll(0, PFX);
}

//+------------------------------------------------------------------+
//| Recomputes the LuxAlgo logic on closed bars (non-repainting,     |
//| i.e. Pine's backpaint = false behaviour)                         |
//+------------------------------------------------------------------+
bool Compute(TLState &st)
{
   ZeroMemory(st);
   const int L = InpLength;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int need = MathMax(InpCalcBars, L * 4 + 10);
   int N = CopyRates(_Symbol, _Period, 1, need, r); // closed bars only, oldest first
   if(N < L * 3 + 5) return false;

   double atr = 0, trSum = 0;
   double upper = 0, lower = 0, slopePh = 0, slopePl = 0;
   bool   havePh = false, havePl = false;
   int    upos = 0, dnos = 0, uposPrev = 0, dnosPrev = 0;
   int    phPivotIdx = -1, plPivotIdx = -1;
   double phVal = 0, plVal = 0;
   const double varN = (L * (double)L - 1.0) / 12.0; // variance of bar index over L bars

   for(int i = 0; i < N; i++)
   {
      //--- ATR (RMA, like Pine ta.atr)
      double tr = (i == 0) ? r[i].high - r[i].low
                 : MathMax(r[i].high - r[i].low,
                   MathMax(MathAbs(r[i].high - r[i-1].close), MathAbs(r[i].low - r[i-1].close)));
      if(i < L) { trSum += tr; if(i == L - 1) atr = trSum / L; }
      else        atr = (atr * (L - 1) + tr) / L;

      //--- Slope
      double slope = 0;
      if(i >= L - 1)
      {
         if(InpSlopeMethod == SLOPE_ATR)
            slope = atr / L * InpSlopeMult;
         else
         {
            double mean = 0, meanN = 0, meanCN = 0;
            for(int k = 0; k < L; k++)
            {
               double c = r[i-k].close; double n = i - k;
               mean += c; meanN += n; meanCN += c * n;
            }
            mean /= L; meanN /= L; meanCN /= L;
            if(InpSlopeMethod == SLOPE_STDEV)
            {
               double v = 0;
               for(int k = 0; k < L; k++) v += MathPow(r[i-k].close - mean, 2);
               slope = MathSqrt(v / L) / L * InpSlopeMult;
            }
            else // LINREG
               slope = MathAbs(meanCN - mean * meanN) / varN / 2.0 * InpSlopeMult;
         }
      }

      //--- Pivots (confirmed L bars after the pivot bar)
      bool isPh = false, isPl = false;
      if(i >= 2 * L)
      {
         int p = i - L;
         isPh = true; isPl = true;
         for(int k = 1; k <= L; k++)
         {
            if(r[p-k].high > r[p].high || r[p+k].high >= r[p].high) isPh = false;
            if(r[p-k].low  < r[p].low  || r[p+k].low  <= r[p].low ) isPl = false;
         }
         if(isPh) { phVal = r[p].high; phPivotIdx = p; }
         if(isPl) { plVal = r[p].low;  plPivotIdx = p; }
      }

      //--- Trendlines
      uposPrev = upos; dnosPrev = dnos;
      if(isPh) { slopePh = slope; upper = phVal; havePh = true; } else if(havePh) upper -= slopePh;
      if(isPl) { slopePl = slope; lower = plVal; havePl = true; } else if(havePl) lower += slopePl;

      //--- Breakout state
      if(isPh) upos = 0; else if(havePh && r[i].close > upper - slopePh * L) upos = 1;
      if(isPl) dnos = 0; else if(havePl && r[i].close < lower + slopePl * L) dnos = 1;
   }

   if(upos > uposPrev) st.signal =  1;
   if(dnos > dnosPrev) st.signal = -1;

   if(havePh)
   { st.hasUp = true; st.upT1 = r[phPivotIdx].time; st.upP1 = phVal;
     st.upT2 = r[N-1].time; st.upP2 = upper - slopePh * L; }
   if(havePl)
   { st.hasDn = true; st.dnT1 = r[plPivotIdx].time; st.dnP1 = plVal;
     st.dnT2 = r[N-1].time; st.dnP2 = lower + slopePl * L; }
   return true;
}

//+------------------------------------------------------------------+
void DrawLine(string name, datetime t1, double p1, datetime t2, double p2, color c)
{
   if(ObjectFind(0, name) < 0) ObjectCreate(0, name, OBJ_TREND, 0, t1, p1, t2, p2);
   ObjectMove(0, name, 0, t1, p1);
   ObjectMove(0, name, 1, t2, p2);
   ObjectSetInteger(0, name, OBJPROP_COLOR, c);
   ObjectSetInteger(0, name, OBJPROP_STYLE, STYLE_DASH);
   ObjectSetInteger(0, name, OBJPROP_RAY_RIGHT, true);
   ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
}

void DrawArrow(int dir)
{
   datetime t = iTime(_Symbol, _Period, 1);
   string name = PFX + "B_" + IntegerToString((long)t);
   double price = dir > 0 ? iLow(_Symbol, _Period, 1) : iHigh(_Symbol, _Period, 1);
   ObjectCreate(0, name, dir > 0 ? OBJ_ARROW_BUY : OBJ_ARROW_SELL, 0, t, price);
   ObjectSetInteger(0, name, OBJPROP_COLOR, dir > 0 ? InpUpColor : InpDnColor);
}

//+------------------------------------------------------------------+
int CountPositions(int type = -1)
{
   int cnt = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(type >= 0 && PositionGetInteger(POSITION_TYPE) != type) continue;
      cnt++;
   }
   return cnt;
}

double NormalizeLot(double lots)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minL = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxL = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   lots = MathFloor(lots / step) * step;
   return MathMax(minL, MathMin(maxL, lots));
}

double CalcLot(double slDist)
{
   if(InpLotMode == LOT_FIXED) return NormalizeLot(InpFixedLot);
   double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   if(tickSize <= 0 || tickValue <= 0 || slDist <= 0) return NormalizeLot(InpFixedLot);
   double riskMoney  = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0;
   double lossPerLot = slDist / tickSize * tickValue;
   return NormalizeLot(riskMoney / lossPerLot);
}

double GetSLDistance(double entry)
{
   double minDist = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 5) * _Point;
   return MathMax(InpSL_Points * _Point, minDist);
}

void OpenTrade(bool isBuy)
{
   double entry  = isBuy ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double slDist = GetSLDistance(entry);
   double minDist = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 5) * _Point;
   double tpDist = MathMax(InpTP_Points * _Point, minDist);

   double sl = NormalizeDouble(isBuy ? entry - slDist : entry + slDist, _Digits);
   double tp = NormalizeDouble(isBuy ? entry + tpDist : entry - tpDist, _Digits);
   double lots = CalcLot(slDist);

   bool ok = isBuy ? trade.Buy(lots, _Symbol, 0, sl, tp, "TL Break Buy")
                   : trade.Sell(lots, _Symbol, 0, sl, tp, "TL Break Sell");
   if(!ok) Print("Order failed: ", trade.ResultRetcode(), " ", trade.ResultRetcodeDescription());
}

//+------------------------------------------------------------------+
void OnTick()
{
   datetime t = iTime(_Symbol, _Period, 0);
   if(t == lastBarTime) return;          // act once per closed bar
   lastBarTime = t;

   TLState st;
   if(!Compute(st)) return;

   if(InpDrawLines)
   {
      if(st.hasUp) DrawLine(PFX + "Upper", st.upT1, st.upP1, st.upT2, st.upP2, InpUpColor);
      if(st.hasDn) DrawLine(PFX + "Lower", st.dnT1, st.dnP1, st.dnT2, st.dnP2, InpDnColor);
      if(st.signal != 0) DrawArrow(st.signal);
   }

   if(st.signal == 0) return;
   if(InpMaxSpreadPts > 0 && SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) > InpMaxSpreadPts) return;

   if(st.signal == 1)
   {
      if(InpAllowBuy && CountPositions() == 0) OpenTrade(true);
   }
   else
   {
      if(InpAllowSell && CountPositions() == 0) OpenTrade(false);
   }
}
//+------------------------------------------------------------------+

