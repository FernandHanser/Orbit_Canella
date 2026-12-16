// Genera el PDF oficial de una contraseña de STOD con el formato Crystal CPRO_Contrasenas03.rpt,
// igual que CPRO_Contrasenas.aspx: datos de CPRO_RepContrasenas (solo lectura) -> .rpt -> PDF.
// No escribe en STOD ni envía correos. La cadena de conexión llega por la variable STOD_CONN.
//
// Uso: GenerarPdfContrasena.exe <IdContrasena> <IdEmpresa> <ruta.rpt> <salida.pdf>
// Compilar: ver compilar.ps1 (necesita Crystal Reports for .NET Framework 4.0 instalado).
using System;
using System.Data;
using System.Data.SqlClient;
using CrystalDecisions.CrystalReports.Engine;
using CrystalDecisions.Shared;

class GenerarPdfContrasena
{
    // Solo STOD de pruebas y STOD de producción, los mismos en que ORBIT deja grabar (stod_escritura.py)
    static readonly string[] SERVIDORES_PERMITIDOS = { "SRV-DESAIT5", "SRV-STOD2022" };
    const string BASE_STOD = "STOD_SAPBONE";

    static int Main(string[] args)
    {
        if (args.Length != 4)
        {
            Console.Error.WriteLine("Uso: GenerarPdfContrasena.exe <IdContrasena> <IdEmpresa> <ruta.rpt> <salida.pdf>");
            return 2;
        }
        int contrasena, empresa;
        if (!int.TryParse(args[0], out contrasena) || !int.TryParse(args[1], out empresa))
        {
            Console.Error.WriteLine("IdContrasena e IdEmpresa deben ser números.");
            return 2;
        }
        string rutaRpt = args[2], salida = args[3];
        string conexion = Environment.GetEnvironmentVariable("STOD_CONN");
        if (string.IsNullOrEmpty(conexion))
        {
            Console.Error.WriteLine("Falta la variable STOD_CONN.");
            return 2;
        }

        try
        {
            DataTable datos = new DataTable("Datos");
            using (SqlConnection cnn = new SqlConnection(conexion))
            {
                cnn.Open();
                using (SqlCommand cmd = new SqlCommand("SELECT @@SERVERNAME, DB_NAME()", cnn))
                using (SqlDataReader r = cmd.ExecuteReader())
                {
                    r.Read();
                    if (Array.IndexOf(SERVIDORES_PERMITIDOS, r.GetString(0).ToUpperInvariant()) < 0
                        || !BASE_STOD.Equals(r.GetString(1), StringComparison.OrdinalIgnoreCase))
                    {
                        Console.Error.WriteLine("Bloqueado: no es STOD de pruebas ni de producción (" + r.GetString(0) + "/" + r.GetString(1) + ").");
                        return 3;
                    }
                }
                // Mismos parámetros que la pantalla de STOD; el procedimiento solo hace SELECT.
                // Se envuelve en una transacción que siempre se revierte.
                using (SqlTransaction tx = cnn.BeginTransaction())
                using (SqlCommand cmd = new SqlCommand("CPRO_RepContrasenas", cnn, tx))
                {
                    cmd.CommandType = CommandType.StoredProcedure;
                    cmd.CommandTimeout = 120;
                    cmd.Parameters.AddWithValue("@Contrasena", contrasena.ToString());
                    cmd.Parameters.AddWithValue("@Nota", "0");
                    cmd.Parameters.AddWithValue("@IdEmpresa", empresa);
                    new SqlDataAdapter(cmd).Fill(datos);
                    tx.Rollback();
                }
            }
            if (datos.Rows.Count == 0)
            {
                Console.Error.WriteLine("La contraseña " + contrasena + " no existe en la empresa " + empresa + ".");
                return 4;
            }

            using (ReportDocument reporte = new ReportDocument())
            {
                reporte.Load(rutaRpt);
                reporte.SetDataSource(datos);
                reporte.ExportToDisk(ExportFormatType.PortableDocFormat, salida);
                reporte.Close();
            }
            Console.WriteLine("OK " + datos.Rows.Count + " linea(s) -> " + salida);
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex.GetType().Name + ": " + ex.Message);
            return 1;
        }
    }
}
