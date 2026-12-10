//+------------------------------------------------------------------+
//| LuxAlgo_TrendlineBreakout_EA.mq5                                  |
//| MQL5 port of Pine v5 "Trendlines with Breaks [LuxAlgo]".          |
//| Pivot/slope/trendline/breakout math is reproduced as-is on closed |
//| bars only (no repainting). Pine has no trade-management concept, |
//| so the only logic added: buy on upward breakout, sell on          |
//| downward breakout, flip on opposite signal, no SL/TP anywhere.    |
//+------------------------------------------------------------------+
#include <Trade\Trade.mqh>

enum ENUM_SLOPE_METHOD { SLOPE_ATR, SLOPE_STDEV, SLOPE_LINREG };

input int               InpLength      = 14;        // Swing Detection Lookback
input double             InpMult        = 1.0;       // Slope
input ENUM_SLOPE_METHOD  InpCalcMethod  = SLOPE_ATR;  // Slope Calculation Method
input double             InpLots        = 0.01;       // Trade volume (not in original indicator)
input int                InpWarmupBars  = 20000;      // ponytail: finite warm-up window, state decays fast via new pivots, raise if needed
input ulong              InpMagic       = 20261210;   // Magic number
input bool               InpRunSelfTest = false;      // Print a sanity check for the Linreg variance constant

CTrade trade;

double g_upper=0, g_lower=0;
double g_slopePh=0, g_slopePl=0;
int    g_upos=0, g_dnos=0;

double g_atr=0, g_trSum=0;
int    g_trCount=0;

double g_srcBuf[];
int    g_srcCount=0;
long   g_n=-1;

datetime g_lastBarOpenTime=0;

int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   if(InpRunSelfTest) SelfTest();

   int total = Bars(_Symbol,_Period);
   int cap   = MathMin(total-1, InpWarmupBars);
   for(int s=cap; s>=1; s--)
      ProcessBar(s,false);

   g_lastBarOpenTime = iTime(_Symbol,_Period,0);
   return(INIT_SUCCEEDED);
}

void OnTick()
{
   datetime t0 = iTime(_Symbol,_Period,0);
   if(t0==g_lastBarOpenTime) return;
   g_lastBarOpenTime = t0;
   ProcessBar(1,true);
}

bool IsPivot(int candidateShift,bool high)
{
   double val = high ? iHigh(_Symbol,_Period,candidateShift) : iLow(_Symbol,_Period,candidateShift);
   for(int i=candidateShift-InpLength; i<=candidateShift+InpLength; i++)
   {
      if(i==candidateShift) continue;
      double v = high ? iHigh(_Symbol,_Period,i) : iLow(_Symbol,_Period,i);
      if(high ? (v>=val) : (v<=val)) return false;
   }
   return true;
}

double ComputeSlope()
{
   switch(InpCalcMethod)
   {
      case SLOPE_ATR:
         return (g_trCount>=InpLength) ? g_atr/InpLength*InpMult : 0.0;

      case SLOPE_STDEV:
      {
         if(g_srcCount<InpLength) return 0.0;
         double mean=0; for(int i=0;i<InpLength;i++) mean+=g_srcBuf[i]; mean/=InpLength;
         double var=0;  for(int i=0;i<InpLength;i++) var+=(g_srcBuf[i]-mean)*(g_srcBuf[i]-mean); var/=InpLength;
         return MathSqrt(var)/InpLength*InpMult;
      }

      case SLOPE_LINREG:
      {
         if(g_srcCount<InpLength) return 0.0;
         double sumSrc=0, sumSrcN=0;
         for(int k=0;k<InpLength;k++)
         {
            long nk = g_n-(InpLength-1)+k;
            sumSrc  += g_srcBuf[k];
            sumSrcN += g_srcBuf[k]*nk;
         }
         double smaSrc = sumSrc/InpLength;
         double smaN   = g_n-(InpLength-1)/2.0;
         double varN   = (InpLength*(double)InpLength-1.0)/12.0; // variance of consecutive ints is translation-invariant & constant
         return MathAbs(sumSrcN/InpLength - smaSrc*smaN)/varN/2.0*InpMult;
      }
   }
   return 0.0;
}

void ProcessBar(int shift,bool isLive)
{
   int total = Bars(_Symbol,_Period);
   double closeS = iClose(_Symbol,_Period,shift);
   double highS  = iHigh(_Symbol,_Period,shift);
   double lowS   = iLow(_Symbol,_Period,shift);
   double prevClose = (shift+1<total) ? iClose(_Symbol,_Period,shift+1) : closeS;

   g_n++;

   int sz = ArraySize(g_srcBuf);
   if(sz<InpLength){ ArrayResize(g_srcBuf,sz+1); g_srcBuf[sz]=closeS; }
   else { for(int i=0;i<InpLength-1;i++) g_srcBuf[i]=g_srcBuf[i+1]; g_srcBuf[InpLength-1]=closeS; }
   g_srcCount = ArraySize(g_srcBuf);

   double tr = MathMax(highS-lowS, MathMax(MathAbs(highS-prevClose), MathAbs(lowS-prevClose)));
   if(g_trCount<InpLength)
   {
      g_trSum += tr; g_trCount++;
      if(g_trCount==InpLength) g_atr = g_trSum/InpLength;
   }
   else g_atr = (g_atr*(InpLength-1)+tr)/InpLength;

   double slope = ComputeSlope();

   bool   phExists=false, plExists=false;
   double phVal=0, plVal=0;
   int    candidateShift = shift+InpLength;
   if(candidateShift+InpLength < total)
   {
      if(IsPivot(candidateShift,true))  { phExists=true; phVal=iHigh(_Symbol,_Period,candidateShift); }
      if(IsPivot(candidateShift,false)) { plExists=true; plVal=iLow(_Symbol,_Period,candidateShift); }
   }

   g_slopePh = phExists ? slope : g_slopePh;
   g_slopePl = plExists ? slope : g_slopePl;

   g_upper = phExists ? phVal : g_upper - g_slopePh;
   g_lower = plExists ? plVal : g_lower + g_slopePl;

   int oldUpos = g_upos, oldDnos = g_dnos;
   int newUpos = phExists ? 0 : ((closeS > g_upper - g_slopePh*InpLength) ? 1 : oldUpos);
   int newDnos = plExists ? 0 : ((closeS < g_lower + g_slopePl*InpLength) ? 1 : oldDnos);
   g_upos = newUpos; g_dnos = newDnos;

   bool buySignal  = (newUpos > oldUpos);
   bool sellSignal = (newDnos > oldDnos);

   if(isLive)
   {
      if(buySignal)  { PrintFormat("[Signal] BUY breakout at %s close=%.5f",  TimeToString(iTime(_Symbol,_Period,shift)), closeS); DoBuy();  }
      if(sellSignal) { PrintFormat("[Signal] SELL breakout at %s close=%.5f", TimeToString(iTime(_Symbol,_Period,shift)), closeS); DoSell(); }
   }
}

bool HasPosition(ENUM_POSITION_TYPE type)
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      if(PositionGetTicket(i)==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
      if((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE)==type) return true;
   }
   return false;
}

void CloseOpposite(ENUM_POSITION_TYPE type)
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
      if((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE)==type)
         trade.PositionClose(ticket);
   }
}

void DoBuy()
{
   CloseOpposite(POSITION_TYPE_SELL);
   if(!HasPosition(POSITION_TYPE_BUY))
   {
      if(!trade.Buy(InpLots,_Symbol,0,0,0,"LuxAlgo TL Buy"))
         PrintFormat("[TradeFail] Buy retcode=%d (%s)", trade.ResultRetcode(), trade.ResultRetcodeDescription());
   }
}

void DoSell()
{
   CloseOpposite(POSITION_TYPE_BUY);
   if(!HasPosition(POSITION_TYPE_SELL))
   {
      if(!trade.Sell(InpLots,_Symbol,0,0,0,"LuxAlgo TL Sell"))
         PrintFormat("[TradeFail] Sell retcode=%d (%s)", trade.ResultRetcode(), trade.ResultRetcodeDescription());
   }
}

void SelfTest()
{
   int L = InpLength;
   double meanN=(L-1)/2.0, bruteVar=0;
   for(int i=0;i<L;i++) bruteVar += (i-meanN)*(i-meanN);
   bruteVar/=L;
   double constVar = (L*(double)L-1.0)/12.0;
   bool ok = MathAbs(bruteVar-constVar) < 1e-9;
   PrintFormat("[SelfTest] variance(n,%d) constant check: %s (brute=%.6f const=%.6f)",
               L, ok?"PASS":"FAIL", bruteVar, constVar);
}
