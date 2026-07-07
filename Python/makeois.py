
import QuantLib as ql
from datetime import datetime as dt
from z_spread import avg_keyrate_index, get_instruments_cashflows_df, make_rub_ois


def construct_swap(forecast_curve, spec, spread, term):
    if spec == 'RUB KEY RATE A 1M AVG 1D LOAN':
        kwargs = dict(
            # receiveFixed,
            # swapType,
            # nominal = 1_000.00,
            settlementDays=1,
            # effectiveDate,
            # terminationDate,
            dateGenerationRule=ql.DateGeneration.Forward,
            # fixedLegRule = qL. DateGeneration. Forward,
            # overnightLegRule = ql. DateGeneration. Forward,
            paymentFrequency=ql.Monthly,
            # fixedLegPaymentFrequency = ql. Monthly,
            # overnightLegPaymentFrequency = al. Monthly,
            paymentAdjustmentConvention=ql.ModifiedFollowing,
            # paymentLag,
            paymentCalendar=ql.Russia(),
            calendar=ql.Russia(),
            # fixedLegCalendar = ql. Russia,
            # overnightLegCalendar = ql. RussiaO,
            convention=ql.Unadjusted,
            # fixedLegConvention = ql.Unadjusted,
            # overnightLegConvention = ql.Unadjusted,
            # terminationDateConvention,
            # fixedLegTerminationDateConvention, #overnightLegTerminationDateConvention,
            # endofMonth,
            # maturityEndofMonth,
            # fixedLegEndofMlonth，
            # overnightLegEndofMonth,
            # fixedLegDayCount,
            # overnightLegSpread,
            # discountingTermStructure,
            # telescopicalvedates,
            averagingMethod=ql.RateAveraging.Simple,
            lookbackDays=1,
            # LockoutDays,
            # applyobservationShift,
            # pricingEngine
        )
        kr_index = avg_keyrate_index(forecast_curve)
        # load_f1xings(forecast_curve.referenceDate().to_date(), kr_index)
        swap = ql.MakeOIS(swapTenor=ql.Period(term),
                          overnightIndex=kr_index,
                          fixedRate=0.0, 
                          fwdStart=ql.Period(0, ql.Days), 
                          **kwargs)
        
        
        # today = forecast_curve.referenceDate()
        # value_date = ql.Russia().advance(today, 1, ql.Days)
        # maturiry_date = ql.NullCalendar().advance(value_date, 3, ql.Years)
        
        # schedule = ql.MakeSchedule(
        #     effectiveDate=value_date,
        #     terminationDate=maturiry_date,
        #     tenor=ql.Period("3Y"),
        #     frequency=ql.Monthly,
        #     calendar=ql.NullCalendar(),
        #     convention=ql.Unadjusted,
        #     rule=ql.DateGeneration.Forward
        # )
        # swap = ql.OvernightIndexedSwap(
        #     ql.Swap.Payer,
        #     1_000,
        #     schedule,
        #     0.0,
        #     ql.ActualActual(ql.ActualActual.ISDA),
        #     kr_index,
        #     0.0,
        #     0,
        #     ql.ModifiedFollowing,
        #     ql.Russia(),
        #     False,
        #     ql.RateAveraging.Compound,
        #     1,
        #     0,
        #     False
        # )

        return swap


def main():
    curve_date = dt(2026, 2, 27)
    today = ql.Date().from_date(curve_date)
    ql.Settings.instance().evaluationDate = today
    # forecast_curve = make_rub_ois(curve_date)

    forecast_curve = ql.YieldTermStructureHandle(ql.FlatForward(today, 
                                                                ql.QuoteHandle(ql.SimpleQuote(0.20)), 
                                                                ql.ActualActual(ql.ActualActual.ISDA)))
    swap = construct_swap(
        forecast_curve, 'RUB KEY RATE A 1M AVG 1D LOAN', 0.0, "3Y")
    

    get_instruments_cashflows_df(swap).to_excel(r'out/makeois.xlsx')


if __name__ == "__main__":
    main()
