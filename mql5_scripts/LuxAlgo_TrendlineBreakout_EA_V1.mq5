//+------------------------------------------------------------------+
//| LuxAlgo_TrendlineBreakout_EA_V1.mq5                               |
//| LuxAlgo Trendlines with Breaks port with optional regime filters, |
//| daily/weekend entry controls, and stepped ratchet trailing.       |
//| Entries are evaluated only on newly closed bars.                  |
//| Target chart: XAUUSD M15.                                         |
//+------------------------------------------------------------------+
#include <Trade\Trade.mqh>

enum ENUM_SLOPE_METHOD { SLOPE_ATR, SLOPE_STDEV, SLOPE_LINREG };

input int               InpLength             = 14;          // Swing Detection Lookback
input double            InpMult               = 1.0;         // Slope
input ENUM_SLOPE_METHOD  InpCalcMethod         = SLOPE_ATR;   // Slope Calculation Method
input double            InpLots               = 0.01;        // Trade volume
input int                InpWarmupBars         = 20000;       // Finite state warm-up window
input ulong              InpMagic              = 20261210;    // Magic number
input bool               InpRunSelfTest        = false;       // Print Linreg variance check

// Entry controls.
input int                InpMaxTradesPerDay    = 2;           // 0 disables the daily cap
input bool               InpBlockWeekend       = true;        // Block Saturday/Sunday entries

// Current-timeframe trend regime confirmation.
input bool               InpUseTrendFilter     = true;
input int                InpFastEMA             = 9;
input int                InpSlowEMA             = 15;
input int                InpSlopeLookback       = 5;
input double             InpMinEmaSlopeATR      = 0.15;
input int                InpADXPeriod           = 14;
input double             InpMinADX              = 20.0;

// Initial risk and stepped trailing. TP is intentionally always zero.
input bool               InpUseSteppedTrail     = true;
input double             InpATR_SL_Mult         = 1.5;
input double             InpStage1_TriggerR     = 3.0;
input double             InpStage1_LockR        = 1.3;
input double             InpStage2_TriggerR     = 5.2;
input double             InpStage2_LockR        = 3.0;
input double             InpTrailStepR          = 2.0;
input double             InpTrailDistanceR      = 2.0;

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
int      g_fastEmaHandle=INVALID_HANDLE;
int      g_slowEmaHandle=INVALID_HANDLE;
int      g_adxHandle=INVALID_HANDLE;
int      g_atrHandle=INVALID_HANDLE;

int      g_tradeDay=-1;
int      g_tradeYear=-1;
int      g_tradesToday=0;

struct PositionRisk
{
   ulong  ticket;
   double entry;
   double r;
   int    stage;
   double lastStepR;
};
PositionRisk g_positionRisks[];

int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);

   if(InpLength<2 || InpFastEMA<1 || InpSlowEMA<1 || InpSlopeLookback<1 || InpADXPeriod<1)
      return INIT_PARAMETERS_INCORRECT;
   if(InpATR_SL_Mult<=0 || InpStage1_TriggerR<=0 || InpStage1_LockR<0 ||
      InpStage2_TriggerR<=InpStage1_TriggerR || InpStage2_LockR<InpStage1_LockR ||
      InpTrailStepR<=0 || InpTrailDistanceR<=0)
      return INIT_PARAMETERS_INCORRECT;

   g_fastEmaHandle = iMA(_Symbol,_Period,InpFastEMA,0,MODE_EMA,PRICE_CLOSE);
   g_slowEmaHandle = iMA(_Symbol,_Period,InpSlowEMA,0,MODE_EMA,PRICE_CLOSE);
   g_adxHandle     = iADX(_Symbol,_Period,InpADXPeriod);
   g_atrHandle     = iATR(_Symbol,_Period,14);
   if(g_fastEmaHandle==INVALID_HANDLE || g_slowEmaHandle==INVALID_HANDLE ||
      g_adxHandle==INVALID_HANDLE || g_atrHandle==INVALID_HANDLE)
   {
      PrintFormat("[InitFail] Could not create trend filter handles. error=%d",GetLastError());
      return INIT_FAILED;
   }

   if(InpRunSelfTest) SelfTest();

   int total = Bars(_Symbol,_Period);
   int cap   = MathMin(total-1, InpWarmupBars);
   for(int s=cap; s>=1; s--)
      ProcessBar(s,false);

   UpdateTradeDay();
   g_lastBarOpenTime = iTime(_Symbol,_Period,0);
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(g_fastEmaHandle!=INVALID_HANDLE) IndicatorRelease(g_fastEmaHandle);
   if(g_slowEmaHandle!=INVALID_HANDLE) IndicatorRelease(g_slowEmaHandle);
   if(g_adxHandle!=INVALID_HANDLE)     IndicatorRelease(g_adxHandle);
   if(g_atrHandle!=INVALID_HANDLE)     IndicatorRelease(g_atrHandle);
}

void OnTick()
{
   UpdateTradeDay();
   if(InpUseSteppedTrail) ManageTrailing();

   datetime t0 = iTime(_Symbol,_Period,0);
   if(t0==g_lastBarOpenTime) return;
   g_lastBarOpenTime = t0;
   ProcessBar(1,true);
}

void UpdateTradeDay()
{
   MqlDateTime now;
   datetime serverTime=TimeTradeServer();
   if(serverTime<=0) serverTime=TimeCurrent();
   TimeToStruct(serverTime,now);
   if(now.year!=g_tradeYear || now.day_of_year!=g_tradeDay)
   {
      g_tradeYear=now.year;
      g_tradeDay=now.day_of_year;
      g_tradesToday=0;
      PrintFormat("[DAY] New server trading day: %04d-%02d-%02d",now.year,now.mon,now.day);
   }
}

bool IsWeekend()
{
   MqlDateTime now;
   datetime serverTime=TimeTradeServer();
   if(serverTime<=0) serverTime=TimeCurrent();
   TimeToStruct(serverTime,now);
   return now.day_of_week==0 || now.day_of_week==6;
}

bool CopyValue(const int handle,const int buffer,const int shift,double &value)
{
   double values[1];
   if(CopyBuffer(handle,buffer,shift,1,values)!=1) return false;
   value=values[0];
   return MathIsValidNumber(value);
}

bool PassTrendFilter(const bool isBuy)
{
   if(!InpUseTrendFilter) return true;

   double fast=0, slow=0, slowPast=0, adx=0, atr=0;
   if(!CopyValue(g_fastEmaHandle,0,1,fast) ||
      !CopyValue(g_slowEmaHandle,0,1,slow) ||
      !CopyValue(g_slowEmaHandle,0,1+InpSlopeLookback,slowPast) ||
      !CopyValue(g_adxHandle,0,1,adx) ||
      !CopyValue(g_atrHandle,0,1,atr) || atr<=0)
   {
      Print("[FILTER] Trend indicators are not ready");
      return false;
   }

   double slope=MathAbs(slow-slowPast);
   bool strength=adx>=InpMinADX;
   bool nonFlat=slope>=(InpMinEmaSlopeATR*atr);
   bool aligned=isBuy ? (fast>slow && slow>slowPast) : (fast<slow && slow<slowPast);
   if(!strength || !nonFlat || !aligned)
   {
      PrintFormat("[FILTER] Sideways/Flat EMA: side=%s ADX=%.2f slope=%.5f required=%.5f fast=%.5f slow=%.5f",
                  isBuy?"BUY":"SELL",adx,slope,InpMinEmaSlopeATR*atr,fast,slow);
      return false;
   }
   return true;
}

bool CanEnter(const bool isBuy)
{
   UpdateTradeDay();
   if(InpMaxTradesPerDay>0 && g_tradesToday>=InpMaxTradesPerDay)
   {
      PrintFormat("[FILTER] Max daily trades reached: %d",g_tradesToday);
      return false;
   }
   if(InpBlockWeekend && IsWeekend())
   {
      Print("[FILTER] Weekend block");
      return false;
   }
   return PassTrendFilter(isBuy);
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
         double varN   = (InpLength*(double)InpLength-1.0)/12.0;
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
   bool phExists=false, plExists=false;
   double phVal=0, plVal=0;
   int candidateShift = shift+InpLength;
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
   if(!isLive) return;

   if(buySignal)
   {
      PrintFormat("[Signal] BUY breakout at %s close=%.5f",TimeToString(iTime(_Symbol,_Period,shift)),closeS);
      if(CanEnter(true)) DoBuy();
   }
   if(sellSignal)
   {
      PrintFormat("[Signal] SELL breakout at %s close=%.5f",TimeToString(iTime(_Symbol,_Period,shift)),closeS);
      if(CanEnter(false)) DoSell();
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

int RiskIndex(const ulong ticket)
{
   for(int i=0;i<ArraySize(g_positionRisks);i++)
      if(g_positionRisks[i].ticket==ticket) return i;
   return -1;
}

void RegisterPosition(const ulong ticket)
{
   if(ticket==0 || !PositionSelectByTicket(ticket)) return;
   double entry=PositionGetDouble(POSITION_PRICE_OPEN);
   double sl=PositionGetDouble(POSITION_SL);
   double r=MathAbs(entry-sl);
   if(r<=0) return;
   int index=RiskIndex(ticket);
   if(index<0)
   {
      index=ArraySize(g_positionRisks);
      ArrayResize(g_positionRisks,index+1);
   }
   g_positionRisks[index].ticket=ticket;
   g_positionRisks[index].entry=entry;
   g_positionRisks[index].r=r;
   g_positionRisks[index].stage=0;
   g_positionRisks[index].lastStepR=InpStage2_TriggerR;
}

bool IsTrailingProtected(const ulong ticket)
{
   if(!PositionSelectByTicket(ticket)) return false;
   int index=RiskIndex(ticket);
   if(index<0) RegisterPosition(ticket);
   index=RiskIndex(ticket);
   if(index<0 || g_positionRisks[index].r<=0) return false;
   ENUM_POSITION_TYPE type=(ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
   double price=(type==POSITION_TYPE_BUY) ? SymbolInfoDouble(_Symbol,SYMBOL_BID) : SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double profitR=(type==POSITION_TYPE_BUY) ? (price-g_positionRisks[index].entry)/g_positionRisks[index].r : (g_positionRisks[index].entry-price)/g_positionRisks[index].r;
   return profitR>=InpStage1_TriggerR;
}

bool CloseOpposite(ENUM_POSITION_TYPE type)
{
   bool canOpen=true;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || PositionGetString(POSITION_SYMBOL)!=_Symbol || (ulong)PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
      if((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE)!=type) continue;
      if(IsTrailingProtected(ticket))
      {
         PrintFormat("[Reverse] Keeping protected position %I64u; opposite signal ignored",ticket);
         canOpen=false;
         continue;
      }
      if(!trade.PositionClose(ticket))
      {
         PrintFormat("[TradeFail] Close opposite ticket=%I64u retcode=%d (%s)",ticket,trade.ResultRetcode(),trade.ResultRetcodeDescription());
         canOpen=false;
      }
   }
   return canOpen;
}

double MinimumStopDistance()
{
   return (double)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
}

double EntryATR()
{
   double atr=0;
   if(CopyValue(g_atrHandle,0,1,atr) && atr>0) return atr;
   return g_atr;
}

bool TradeAccepted()
{
   uint code=trade.ResultRetcode();
   return code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL || code==TRADE_RETCODE_PLACED;
}

ulong FindPositionTicket(ENUM_POSITION_TYPE type)
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || PositionGetString(POSITION_SYMBOL)!=_Symbol || (ulong)PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
      if((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE)==type) return ticket;
   }
   return 0;
}

void DoBuy()
{
   if(!CloseOpposite(POSITION_TYPE_SELL)) return;
   if(HasPosition(POSITION_TYPE_BUY)) return;
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double r=MathMax(EntryATR()*InpATR_SL_Mult,MinimumStopDistance());
   if(ask<=0 || r<=0) return;
   double sl=NormalizeDouble(ask-r,_Digits);
      if(!trade.Buy(InpLots,_Symbol,0,sl,0,"LuxAlgo V1 Buy"))
   {
      PrintFormat("[TradeFail] Buy retcode=%d (%s)",trade.ResultRetcode(),trade.ResultRetcodeDescription());
      return;
   }
   if(TradeAccepted())
   {
      g_tradesToday++;
      RegisterPosition(FindPositionTicket(POSITION_TYPE_BUY));
      PrintFormat("[Entry] BUY accepted; tradesToday=%d initialR=%.5f",g_tradesToday,r);
   }
}

void DoSell()
{
   if(!CloseOpposite(POSITION_TYPE_BUY)) return;
   if(HasPosition(POSITION_TYPE_SELL)) return;
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double r=MathMax(EntryATR()*InpATR_SL_Mult,MinimumStopDistance());
   if(bid<=0 || r<=0) return;
   double sl=NormalizeDouble(bid+r,_Digits);
   if(!trade.Sell(InpLots,_Symbol,0,sl,0,"LuxAlgo V1 Sell"))
   {
      PrintFormat("[TradeFail] Sell retcode=%d (%s)",trade.ResultRetcode(),trade.ResultRetcodeDescription());
      return;
   }
   if(TradeAccepted())
   {
      g_tradesToday++;
      RegisterPosition(FindPositionTicket(POSITION_TYPE_SELL));
      PrintFormat("[Entry] SELL accepted; tradesToday=%d initialR=%.5f",g_tradesToday,r);
   }
}

void ManageTrailing()
{
   double minDistance=MinimumStopDistance();
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || PositionGetString(POSITION_SYMBOL)!=_Symbol || (ulong)PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
      if(!PositionSelectByTicket(ticket)) continue;
      if(RiskIndex(ticket)<0) RegisterPosition(ticket);
      int index=RiskIndex(ticket);
      if(index<0 || g_positionRisks[index].r<=0) continue;

      ENUM_POSITION_TYPE type=(ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
      double entry=g_positionRisks[index].entry;
      double r=g_positionRisks[index].r;
      double price=(type==POSITION_TYPE_BUY) ? SymbolInfoDouble(_Symbol,SYMBOL_BID) : SymbolInfoDouble(_Symbol,SYMBOL_ASK);
      double currentSL=PositionGetDouble(POSITION_SL);
      double profitR=(type==POSITION_TYPE_BUY) ? (price-entry)/r : (entry-price)/r;
      double candidate=0;
      int targetStage=g_positionRisks[index].stage;
      string stageLabel="";

      if(profitR>=InpStage2_TriggerR)
      {
         candidate=type==POSITION_TYPE_BUY ? entry+InpStage2_LockR*r : entry-InpStage2_LockR*r;
         targetStage=2;
         stageLabel="[TRAIL Stage 2]";
         double stepR=MathMax(InpTrailStepR,0.5);
         if(profitR>=g_positionRisks[index].lastStepR+stepR)
         {
            candidate=type==POSITION_TYPE_BUY ? price-InpTrailDistanceR*r : price+InpTrailDistanceR*r;
            g_positionRisks[index].lastStepR=profitR;
            stageLabel="[TRAIL Step]";
         }
      }
      else if(profitR>=InpStage1_TriggerR)
      {
         candidate=type==POSITION_TYPE_BUY ? entry+InpStage1_LockR*r : entry-InpStage1_LockR*r;
         targetStage=1;
         stageLabel="[TRAIL Stage 1]";
      }
      else continue;

      if(type==POSITION_TYPE_BUY)
      {
         candidate=MathMin(candidate,price-minDistance);
         if(candidate<=currentSL+_Point) continue;
      }
      else
      {
         candidate=MathMax(candidate,price+minDistance);
         if(currentSL>0 && candidate>=currentSL-_Point) continue;
      }
      candidate=NormalizeDouble(candidate,_Digits);
      if(!trade.PositionModify(ticket,candidate,0))
      {
         PrintFormat("[TradeFail] Trail ticket=%I64u retcode=%d (%s)",ticket,trade.ResultRetcode(),trade.ResultRetcodeDescription());
         continue;
      }
      if(targetStage>g_positionRisks[index].stage)
      {
         g_positionRisks[index].stage=targetStage;
         PrintFormat("%s ticket=%I64u profitR=%.2f newSL=%.5f",stageLabel,ticket,profitR,candidate);
      }
      else if(stageLabel=="[TRAIL Step]")
         PrintFormat("%s ticket=%I64u profitR=%.2f newSL=%.5f",stageLabel,ticket,profitR,candidate);
   }
}

void SelfTest()
{
   int L=InpLength;
   double meanN=(L-1)/2.0, bruteVar=0;
   for(int i=0;i<L;i++) bruteVar+=(i-meanN)*(i-meanN);
   bruteVar/=L;
   double constVar=(L*(double)L-1.0)/12.0;
   bool ok=MathAbs(bruteVar-constVar)<1e-9;
   PrintFormat("[SelfTest] variance(n,%d) constant check: %s (brute=%.6f const=%.6f)",L,ok?"PASS":"FAIL",bruteVar,constVar);
}
