// Create text parameter FolderPath ending in a path separator.
// Example C:/Pulse360/powerbi/ or /Users/me/pulse360/build/powerbi/
// Create 8 Blank Queries and paste the corresponding let...in block.

// Query name: dim_date
let
    Source = Csv.Document(File.Contents(FolderPath & "dim_date.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"cohort_date",type date},{"month",type text},{"day_of_month",Int64.Type}},"en-US")
 in Typed

// Query name: dim_hour
let
    Source = Csv.Document(File.Contents(FolderPath & "dim_hour.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"hour",Int64.Type},{"hour_label",type text}},"en-US")
 in Typed

// Query name: dim_language
let
    Source = Csv.Document(File.Contents(FolderPath & "dim_language.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"language",type text}},"en-US")
 in Typed

// Query name: dim_channel
let
    Source = Csv.Document(File.Contents(FolderPath & "dim_channel.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"channel",type text}},"en-US")
 in Typed

// Query name: fact_visitor
let
    Source = Csv.Document(File.Contents(FolderPath & "fact_visitor.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"visitor_id",type text},{"cohort_date",type date},{"hour",Int64.Type},{"language",type text},{"channel",type text},{"registered",Int64.Type}},"en-US")
 in Typed

// Query name: fact_booking
let
    Source = Csv.Document(File.Contents(FolderPath & "fact_booking.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    NullWait = Table.ReplaceValue(Headers,"",null,Replacer.ReplaceValue,{"accept_wait_sec"}),
    Typed = Table.TransformColumnTypes(NullWait,{{"booking_id",type text},{"visitor_id",type text},{"cohort_date",type date},{"hour",Int64.Type},{"language",type text},{"channel",type text},{"request_ts",type datetime},{"disposition_ts",type datetime},{"outcome",type text},{"accepted",Int64.Type},{"completed",Int64.Type},{"cancelled",Int64.Type},{"late_cancelled",Int64.Type},{"disposition_wait_sec",Int64.Type},{"accept_wait_sec",Int64.Type}},"en-US")
 in Typed

// Query name: fact_payment
let
    Source = Csv.Document(File.Contents(FolderPath & "fact_payment.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"payment_event_id",type text},{"booking_id",type text},{"cohort_date",type date},{"hour",Int64.Type},{"language",type text},{"channel",type text},{"payment_ts",type datetime},{"payment_type",type text},{"amount_inr",Int64.Type}},"en-US")
 in Typed

// Query name: fact_capacity
let
    Source = Csv.Document(File.Contents(FolderPath & "fact_capacity.csv"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{{"cohort_date",type date},{"hour",Int64.Type},{"language",type text},{"slots",Int64.Type}},"en-US")
 in Typed
